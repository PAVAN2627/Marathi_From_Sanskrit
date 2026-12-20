"""
MOD-03, MOD-04, MOD-05: Rule-Constrained Phoneme Transformer with PanPhon Grounding & InfoNCE Loss.
Matches IEEE Paper Section III equations (1), (9), (10), (11), (12), and (13).
"""
import math
from typing import Optional, Tuple
import torch
import torch.nn as nn
import torch.nn.functional as F


class SinusoidalPositionalEncoding(nn.Module):
    def __init__(self, d_model: int = 256, max_len: int = 128) -> None:
        super().__init__()
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        self.register_buffer("pe", pe.unsqueeze(0))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x + self.pe[:, : x.size(1)]


class CompositePhonemeEmbedding(nn.Module):
    """Eq. (1): e(x_i) = W_p [e_cat(x_i) || f_panphon(x_i)] + P_i."""

    def __init__(self, feature_matrix: torch.Tensor, cat_dim: int = 64, d_model: int = 256, dropout: float = 0.15) -> None:
        super().__init__()
        vocab_size, feat_dim = feature_matrix.shape
        self.cat_embed = nn.Embedding(vocab_size, cat_dim, padding_idx=0)
        self.register_buffer("panphon_features", feature_matrix)
        self.proj = nn.Linear(cat_dim + feat_dim, d_model)
        self.pos_enc = SinusoidalPositionalEncoding(d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, token_ids: torch.Tensor) -> torch.Tensor:
        e_cat = self.cat_embed(token_ids)
        f_pan = self.panphon_features[token_ids]
        combined = torch.cat([e_cat, f_pan], dim=-1)
        return self.dropout(self.pos_enc(self.proj(combined)))


class RuleConstrainedCrossAttention(nn.Module):
    """Eq. (9): Attention(Q, K, V) = softmax((Q K^T) / sqrt(d_k) + gamma * M_rule) V."""

    def __init__(self, d_model: int = 256, n_heads: int = 8, dropout: float = 0.15) -> None:
        super().__init__()
        assert d_model % n_heads == 0
        self.n_heads = n_heads
        self.d_k = d_model // n_heads
        self.q_proj = nn.Linear(d_model, d_model)
        self.k_proj = nn.Linear(d_model, d_model)
        self.v_proj = nn.Linear(d_model, d_model)
        self.out_proj = nn.Linear(d_model, d_model)
        self.dropout = nn.Dropout(dropout)
        self.gamma = nn.Parameter(torch.tensor(1.0))

    def forward(
        self,
        query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        rule_prior: Optional[torch.Tensor] = None,
        src_pad_mask: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        bsz, tgt_len, _ = query.shape
        src_len = key.shape[1]

        q = self.q_proj(query).view(bsz, tgt_len, self.n_heads, self.d_k).transpose(1, 2)
        k = self.k_proj(key).view(bsz, src_len, self.n_heads, self.d_k).transpose(1, 2)
        v = self.v_proj(value).view(bsz, src_len, self.n_heads, self.d_k).transpose(1, 2)

        scores = torch.matmul(q, k.transpose(-2, -1)) / math.sqrt(self.d_k)
        if rule_prior is not None:
            # rule_prior: (bsz, tgt_len, src_len) -> broadcast across heads
            scores = scores + F.softplus(self.gamma) * rule_prior.unsqueeze(1)
        if src_pad_mask is not None:
            scores = scores.masked_fill(src_pad_mask.unsqueeze(1).unsqueeze(2), -1e9)

        attn = self.dropout(F.softmax(scores, dim=-1))
        ctx = torch.matmul(attn, v).transpose(1, 2).contiguous().view(bsz, tgt_len, -1)
        return self.out_proj(ctx), attn.mean(dim=1)


class RuleGuidedDecoderLayer(nn.Module):
    def __init__(self, d_model: int = 256, n_heads: int = 8, d_ff: int = 1024, dropout: float = 0.15) -> None:
        super().__init__()
        self.self_attn = nn.MultiheadAttention(d_model, n_heads, dropout=dropout, batch_first=True)
        self.cross_attn = RuleConstrainedCrossAttention(d_model, n_heads, dropout)
        self.ffn = nn.Sequential(
            nn.Linear(d_model, d_ff),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_ff, d_model),
            nn.Dropout(dropout),
        )
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.norm3 = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(
        self,
        tgt: torch.Tensor,
        memory: torch.Tensor,
        tgt_mask: Optional[torch.Tensor] = None,
        tgt_pad_mask: Optional[torch.Tensor] = None,
        src_pad_mask: Optional[torch.Tensor] = None,
        rule_prior: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        sa_out, _ = self.self_attn(tgt, tgt, tgt, attn_mask=tgt_mask, key_padding_mask=tgt_pad_mask)
        x = self.norm1(tgt + self.dropout(sa_out))
        ca_out, attn_weights = self.cross_attn(x, memory, memory, rule_prior=rule_prior, src_pad_mask=src_pad_mask)
        x = self.norm2(x + self.dropout(ca_out))
        x = self.norm3(x + self.ffn(x))
        return x, attn_weights


class HybridDiachronicTransformer(nn.Module):
    """4-layer Encoder (MOD-03) + 4-layer Rule-Guided Decoder (MOD-04) + InfoNCE Head (MOD-05)."""

    def __init__(
        self,
        feature_matrix: torch.Tensor,
        d_model: int = 256,
        n_heads: int = 8,
        d_ff: int = 1024,
        n_layers: int = 4,
        dropout: float = 0.15,
    ) -> None:
        super().__init__()
        vocab_size = feature_matrix.shape[0]
        self.embedding = CompositePhonemeEmbedding(feature_matrix, cat_dim=64, d_model=d_model, dropout=dropout)

        enc_layer = nn.TransformerEncoderLayer(
            d_model=d_model, nhead=n_heads, dim_feedforward=d_ff, dropout=dropout, batch_first=True, activation="gelu"
        )
        self.encoder = nn.TransformerEncoder(enc_layer, num_layers=n_layers)
        self.decoder_layers = nn.ModuleList(
            [RuleGuidedDecoderLayer(d_model, n_heads, d_ff, dropout) for _ in range(n_layers)]
        )
        self.lm_head = nn.Linear(d_model, vocab_size)

        # MOD-05: Dual-encoder semantic projection heads + learnable temperature
        self.src_sem_proj = nn.Linear(d_model, 128)
        self.tgt_sem_proj = nn.Linear(d_model, 128)
        self.log_temp = nn.Parameter(torch.tensor(math.log(1.0 / 0.07)))

    def encode(self, src_ids: torch.Tensor, src_pad_mask: torch.Tensor) -> torch.Tensor:
        return self.encoder(self.embedding(src_ids), src_key_padding_mask=src_pad_mask)

    def decode(
        self,
        tgt_ids: torch.Tensor,
        memory: torch.Tensor,
        src_pad_mask: torch.Tensor,
        rule_prior: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        tgt_len = tgt_ids.size(1)
        causal_mask = torch.triu(torch.ones(tgt_len, tgt_len, device=tgt_ids.device, dtype=torch.bool), diagonal=1)
        tgt_pad_mask = tgt_ids == 0
        x = self.embedding(tgt_ids)
        attn_weights = torch.empty(0, device=tgt_ids.device)
        for layer in self.decoder_layers:
            x, attn_weights = layer(
                x, memory, tgt_mask=causal_mask, tgt_pad_mask=tgt_pad_mask, src_pad_mask=src_pad_mask, rule_prior=rule_prior
            )
        return self.lm_head(x), attn_weights

    def forward(
        self,
        src_ids: torch.Tensor,
        tgt_in_ids: torch.Tensor,
        rule_prior: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        src_pad_mask = src_ids == 0
        memory = self.encode(src_ids, src_pad_mask)
        logits, _ = self.decode(tgt_in_ids, memory, src_pad_mask, rule_prior=rule_prior)

        # Mean-pooled representations for InfoNCE semantic consistency (MOD-05)
        src_mask_f = (~src_pad_mask).unsqueeze(-1).float()
        src_pool = (memory * src_mask_f).sum(dim=1) / src_mask_f.sum(dim=1).clamp(min=1.0)

        tgt_emb = self.embedding(tgt_in_ids)
        tgt_mask_f = (tgt_in_ids != 0).unsqueeze(-1).float()
        tgt_pool = (tgt_emb * tgt_mask_f).sum(dim=1) / tgt_mask_f.sum(dim=1).clamp(min=1.0)

        z_src = F.normalize(self.src_sem_proj(src_pool), dim=-1)
        z_tgt = F.normalize(self.tgt_sem_proj(tgt_pool), dim=-1)
        return logits, z_src, z_tgt


def compute_composite_loss(
    logits: torch.Tensor,
    targets: torch.Tensor,
    z_src: torch.Tensor,
    z_tgt: torch.Tensor,
    feature_matrix: torch.Tensor,
    log_temp: torch.Tensor,
    alpha: float = 0.3,
    beta: float = 0.2,
    pad_id: int = 0,
) -> Tuple[torch.Tensor, dict]:
    """Eqs. (11), (12), (13): L_total = L_CE + alpha * L_feature + beta * L_semantic."""
    l_ce = F.cross_entropy(logits.reshape(-1, logits.size(-1)), targets.reshape(-1), ignore_index=pad_id)

    # Articulatory feature divergence loss (MSE over expected PanPhon vector)
    probs = F.softmax(logits, dim=-1)
    pred_feat = torch.matmul(probs, feature_matrix)  # (B, T, 24)
    tgt_feat = feature_matrix[targets]
    non_pad = (targets != pad_id).unsqueeze(-1).float()
    l_feat = (((pred_feat - tgt_feat) ** 2) * non_pad).sum() / non_pad.sum().clamp(min=1.0) / 24.0

    # InfoNCE contrastive semantic loss
    temp = torch.exp(log_temp).clamp(max=50.0)
    sim_matrix = torch.matmul(z_src, z_tgt.T) * temp
    labels = torch.arange(z_src.size(0), device=z_src.device)
    l_sem = F.cross_entropy(sim_matrix, labels)

    total = l_ce + alpha * l_feat + beta * l_sem
    return total, {"ce": l_ce.item(), "feature": l_feat.item(), "semantic": l_sem.item(), "total": total.item()}
