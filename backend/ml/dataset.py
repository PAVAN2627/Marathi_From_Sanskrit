"""PyTorch Dataset and DataLoader utilities for Sanskrit -> Marathi cognates."""
import csv
import random
from pathlib import Path
from typing import Dict, List, Tuple
import torch
from torch.utils.data import Dataset

from backend.app.mod01_phonetics import devanagari_to_ipa
from backend.app.mod02_rule_engine import build_rule_prior_matrix
from .vocab import PhonemeVocab


class CognateDataset(Dataset):
    def __init__(self, records: List[Dict[str, str]], vocab: PhonemeVocab) -> None:
        self.samples: List[Tuple[List[int], List[int], List[int], List[List[float]], str, str]] = []
        for row in records:
            src_ipa = devanagari_to_ipa(row["sanskrit"])
            tgt_ipa = devanagari_to_ipa(row["modernMarathi"], strip_final_schwa=True)
            if not src_ipa or not tgt_ipa:
                continue
            src_ids = vocab.encode(src_ipa)
            tgt_in_ids = vocab.encode(tgt_ipa, add_bos=True, add_eos=False)
            tgt_out_ids = vocab.encode(tgt_ipa, add_bos=False, add_eos=True)
            # Align M_rule to (len(tgt_in_ids), len(src_ids))
            raw_prior = build_rule_prior_matrix(src_ipa, tgt_ipa)
            m_rule = [[0.0] * len(src_ids)] + raw_prior
            self.samples.append((src_ids, tgt_in_ids, tgt_out_ids, m_rule, row["sanskrit"], row["modernMarathi"]))

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        return self.samples[idx]


def collate_cognates(batch, pad_id: int = 0):
    max_src = max(len(x[0]) for x in batch)
    max_tgt = max(len(x[1]) for x in batch)
    bsz = len(batch)

    src_tensor = torch.full((bsz, max_src), pad_id, dtype=torch.long)
    tgt_in_tensor = torch.full((bsz, max_tgt), pad_id, dtype=torch.long)
    tgt_out_tensor = torch.full((bsz, max_tgt), pad_id, dtype=torch.long)
    m_rule_tensor = torch.zeros((bsz, max_tgt, max_src), dtype=torch.float32)

    for i, (s_ids, t_in, t_out, prior, _, _) in enumerate(batch):
        src_tensor[i, : len(s_ids)] = torch.tensor(s_ids, dtype=torch.long)
        tgt_in_tensor[i, : len(t_in)] = torch.tensor(t_in, dtype=torch.long)
        tgt_out_tensor[i, : len(t_out)] = torch.tensor(t_out, dtype=torch.long)
        for r_idx, row in enumerate(prior):
            m_rule_tensor[i, r_idx, : len(row)] = torch.tensor(row, dtype=torch.float32)

    return src_tensor, tgt_in_tensor, tgt_out_tensor, m_rule_tensor


def split_by_root_family(
    rows: List[Dict[str, str]],
    seed: int = 42,
) -> Tuple[List[Dict[str, str]], List[Dict[str, str]], List[Dict[str, str]]]:
    """Leak-free 80/10/10 split grouped by Sanskrit root family (rootId)."""
    groups: Dict[str, List[Dict[str, str]]] = {}
    for row in rows:
        key = (row.get("rootId") or "").strip() or (row.get("sanskrit") or "").strip()
        groups.setdefault(key, []).append(row)

    group_keys = sorted(groups.keys())
    rng = random.Random(seed)
    rng.shuffle(group_keys)

    total = len(rows)
    train_rows: List[Dict[str, str]] = []
    val_rows: List[Dict[str, str]] = []
    test_rows: List[Dict[str, str]] = []

    target_train = int(0.8 * total)
    target_val = int(0.1 * total)

    for gk in group_keys:
        bucket = groups[gk]
        if len(train_rows) < target_train:
            train_rows.extend(bucket)
        elif len(val_rows) < target_val:
            val_rows.extend(bucket)
        else:
            test_rows.extend(bucket)

    return train_rows, val_rows, test_rows


def load_splits(
    csv_path: Path,
    seed: int = 42,
) -> Tuple[List[Dict[str, str]], List[Dict[str, str]], List[Dict[str, str]]]:
    with csv_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return split_by_root_family(rows, seed=seed)
