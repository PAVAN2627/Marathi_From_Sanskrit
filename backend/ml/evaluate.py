"""Evaluation metrics: CER (%), PED, Phoneme BLEU, and chrF++."""
import math
from collections import Counter
from typing import Dict, List
import torch

from backend.app.mod01_phonetics import compute_phonetic_edit_distance, ipa_to_devanagari
from backend.app.mod02_rule_engine import build_rule_prior_matrix
from .model import HybridDiachronicTransformer
from .vocab import PhonemeVocab


def ngram_counts(tokens: List[str], n: int) -> Counter:
    return Counter(tuple(tokens[i : i + n]) for i in range(max(0, len(tokens) - n + 1)))


def compute_bleu(refs: List[List[str]], hyps: List[List[str]], max_n: int = 4) -> float:
    precisions: List[float] = []
    ref_len = sum(len(r) for r in refs)
    hyp_len = sum(len(h) for h in hyps)
    if hyp_len == 0:
        return 0.0
    for n in range(1, max_n + 1):
        match = 0
        total = 0
        for r, h in zip(refs, hyps):
            rc = ngram_counts(r, n)
            hc = ngram_counts(h, n)
            for k, v in hc.items():
                match += min(v, rc.get(k, 0))
                total += v
        precisions.append((match + 1.0) / (total + 1.0))
    bp = 1.0 if hyp_len > ref_len else math.exp(1.0 - ref_len / max(hyp_len, 1))
    score = bp * math.exp(sum(math.log(p) for p in precisions) / max_n)
    return round(score * 100.0, 2)


def compute_chrf(refs: List[str], hyps: List[str], max_n: int = 6, beta: float = 2.0) -> float:
    f_scores: List[float] = []
    for n in range(1, max_n + 1):
        match = 0
        hyp_tot = 0
        ref_tot = 0
        for r, h in zip(refs, hyps):
            rc = ngram_counts(list(r), n)
            hc = ngram_counts(list(h), n)
            for k, v in hc.items():
                match += min(v, rc.get(k, 0))
                hyp_tot += v
            ref_tot += sum(rc.values())
        p = match / max(hyp_tot, 1)
        r_rec = match / max(ref_tot, 1)
        if p + r_rec == 0:
            f_scores.append(0.0)
        else:
            f_scores.append(((1 + beta**2) * p * r_rec) / (beta**2 * p + r_rec))
    return round((sum(f_scores) / max_n) * 100.0, 2)


@torch.no_grad()
def greedy_decode(
    model: HybridDiachronicTransformer,
    src_ids: torch.Tensor,
    vocab: PhonemeVocab,
    max_len: int = 32,
) -> List[str]:
    model.eval()
    src_pad_mask = src_ids == vocab.pad_id
    memory = model.encode(src_ids, src_pad_mask)
    source_ipa = vocab.decode(src_ids[0].tolist())
    src_len = src_ids.size(1)

    ys = torch.tensor([[vocab.bos_id]], dtype=torch.long, device=src_ids.device)
    prior_rows: List[List[float]] = [[0.0] * src_len]
    for _ in range(max_len):
        rule_prior = torch.tensor([prior_rows], dtype=torch.float32, device=src_ids.device)
        logits, _ = model.decode(ys, memory, src_pad_mask, rule_prior=rule_prior)
        next_tok = logits[:, -1, :].argmax(dim=-1, keepdim=True)
        ys = torch.cat([ys, next_tok], dim=1)
        if next_tok.item() == vocab.eos_id:
            break
        next_ipa = vocab.itos.get(next_tok.item(), "")
        if next_ipa and source_ipa:
            row = build_rule_prior_matrix(source_ipa, [next_ipa])[0]
            prior_rows.append(row + [0.0] * max(0, src_len - len(row)))
        else:
            prior_rows.append([0.0] * src_len)
    return vocab.decode(ys[0].tolist())


def evaluate_model(
    model: HybridDiachronicTransformer,
    samples: list,
    vocab: PhonemeVocab,
    device: torch.device,
) -> Dict[str, float]:
    refs_ipa: List[List[str]] = []
    hyps_ipa: List[List[str]] = []
    refs_str: List[str] = []
    hyps_str: List[str] = []
    cer_sum = 0.0
    ped_sum = 0.0

    for src_ids, _, tgt_out_ids, _, _, gold_dev in samples:
        src_t = torch.tensor([src_ids], dtype=torch.long, device=device)
        pred_ipa = greedy_decode(model, src_t, vocab)
        gold_ipa = vocab.decode(tgt_out_ids)
        pred_dev = ipa_to_devanagari(pred_ipa)

        lev, ped = compute_phonetic_edit_distance(pred_ipa, gold_ipa)
        cer_sum += (lev / max(len(gold_ipa), 1)) * 100.0
        ped_sum += ped

        refs_ipa.append(gold_ipa)
        hyps_ipa.append(pred_ipa)
        refs_str.append(gold_dev)
        hyps_str.append(pred_dev)

    n = max(len(samples), 1)
    return {
        "cer": round(cer_sum / n, 2),
        "ped": round(ped_sum / n, 2),
        "phoneme_bleu": compute_bleu(refs_ipa, hyps_ipa),
        "chrf_plus_plus": compute_chrf(refs_str, hyps_str),
    }
