"""IPA phoneme vocabulary and 24-dimensional PanPhon articulatory feature matrix."""
from typing import Dict, List
import torch

from backend.app.mod01_phonetics import (
    CONSONANTS,
    INDEPENDENT_VOWELS,
    VOWEL_SIGNS,
    get_feature_vector,
)

PAD_TOKEN = "<pad>"
BOS_TOKEN = "<bos>"
EOS_TOKEN = "<eos>"
UNK_TOKEN = "<unk>"
SPECIAL_TOKENS = [PAD_TOKEN, BOS_TOKEN, EOS_TOKEN, UNK_TOKEN]


class PhonemeVocab:
    """Maps IPA phonemes to integer IDs and 24D articulatory feature tensors."""

    def __init__(self) -> None:
        base_phonemes = sorted(
            set(CONSONANTS.values())
            | set(INDEPENDENT_VOWELS.values())
            | set(VOWEL_SIGNS.values())
            | {"ɦ"}
        )
        self.tokens: List[str] = SPECIAL_TOKENS + base_phonemes
        self.stoi: Dict[str, int] = {tok: idx for idx, tok in enumerate(self.tokens)}
        self.itos: Dict[int, str] = {idx: tok for idx, tok in enumerate(self.tokens)}

        self.pad_id = self.stoi[PAD_TOKEN]
        self.bos_id = self.stoi[BOS_TOKEN]
        self.eos_id = self.stoi[EOS_TOKEN]
        self.unk_id = self.stoi[UNK_TOKEN]

        # Precompute (vocab_size, 24) PanPhon-compatible feature matrix
        feat_rows = [
            [0.0] * 24 if tok in SPECIAL_TOKENS else [float(v) for v in get_feature_vector(tok)]
            for tok in self.tokens
        ]
        self.feature_matrix = torch.tensor(feat_rows, dtype=torch.float32)

    def __len__(self) -> int:
        return len(self.tokens)

    def encode(self, phonemes: List[str], add_bos: bool = False, add_eos: bool = False) -> List[int]:
        ids = [self.stoi.get(p, self.unk_id) for p in phonemes]
        if add_bos:
            ids = [self.bos_id] + ids
        if add_eos:
            ids = ids + [self.eos_id]
        return ids

    def decode(self, ids: List[int]) -> List[str]:
        out: List[str] = []
        for idx in ids:
            tok = self.itos.get(idx, UNK_TOKEN)
            if tok == EOS_TOKEN:
                break
            if tok not in SPECIAL_TOKENS:
                out.append(tok)
        return out
