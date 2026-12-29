"""
Train MOD-03/04/05 Hybrid Rule-Constrained Transformer on backend/data/cognates.csv.

Usage:
  python -m backend.ml.train --epochs 30 --batch-size 16
"""
import argparse
import json
import time
from pathlib import Path
from typing import Dict, List
import torch
from torch.utils.data import DataLoader

from .dataset import CognateDataset, collate_cognates, load_splits
from .evaluate import evaluate_model
from .model import HybridDiachronicTransformer, compute_composite_loss
from .vocab import PhonemeVocab

DEFAULT_CSV = Path(__file__).resolve().parent.parent / "data" / "cognates.csv"
CKPT_DIR = Path(__file__).resolve().parent / "checkpoints"


def train(
    csv_path: Path,
    epochs: int,
    batch_size: int,
    lr: float,
    alpha: float,
    beta: float,
    seed: int,
) -> None:
    torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    vocab = PhonemeVocab()

    train_rows, val_rows, test_rows = load_splits(csv_path, seed=seed)
    train_ds = CognateDataset(train_rows, vocab)
    val_ds = CognateDataset(val_rows, vocab)
    test_ds = CognateDataset(test_rows, vocab)

    print(f"Dataset splits -> Train: {len(train_ds)}, Val: {len(val_ds)}, Test: {len(test_ds)} | Device: {device}")
    train_loader = DataLoader(
        train_ds,
        batch_size=min(batch_size, max(len(train_ds), 1)),
        shuffle=True,
        collate_fn=lambda b: collate_cognates(b, vocab.pad_id),
    )

    model = HybridDiachronicTransformer(vocab.feature_matrix).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(epochs, 1))

    CKPT_DIR.mkdir(parents=True, exist_ok=True)
    ckpt_path = CKPT_DIR / "hybrid_transformer.pt"
    metrics_path = CKPT_DIR / "metrics.json"
    best_val_cer = float("inf")
    training_convergence: List[Dict[str, float]] = []

    for epoch in range(1, epochs + 1):
        t0 = time.time()
        model.train()
        epoch_loss = 0.0
        for src_ids, tgt_in, tgt_out, m_rule in train_loader:
            src_ids = src_ids.to(device)
            tgt_in = tgt_in.to(device)
            tgt_out = tgt_out.to(device)
            m_rule = m_rule.to(device)

            optimizer.zero_grad()
            logits, z_src, z_tgt = model(src_ids, tgt_in, rule_prior=m_rule)
            loss, _ = compute_composite_loss(
                logits,
                tgt_out,
                z_src,
                z_tgt,
                model.embedding.panphon_features,
                model.log_temp,
                alpha=alpha,
                beta=beta,
                pad_id=vocab.pad_id,
            )
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            epoch_loss += loss.item()

        scheduler.step()
        avg_loss = epoch_loss / max(len(train_loader), 1)
        val_metrics = evaluate_model(model, val_ds.samples, vocab, device)
        elapsed = round(time.time() - t0, 1)

        training_convergence.append(
            {
                "epoch": epoch,
                "loss": round(avg_loss, 4),
                "valCer": val_metrics["cer"],
                "valPed": val_metrics["ped"],
                "valChrf": val_metrics["chrf_plus_plus"],
            }
        )

        if val_metrics["cer"] <= best_val_cer:
            best_val_cer = val_metrics["cer"]
            torch.save(
                {
                    "model_state": model.state_dict(),
                    "vocab_tokens": vocab.tokens,
                    "val_metrics": val_metrics,
                },
                ckpt_path,
            )

        if epoch == 1 or epoch % max(1, epochs // 5) == 0 or epoch == epochs:
            print(
                f"Epoch {epoch:03d}/{epochs:03d} ({elapsed}s) | Loss: {avg_loss:.4f} | "
                f"Val CER: {val_metrics['cer']}% | Val PED: {val_metrics['ped']} | "
                f"chrF++: {val_metrics['chrf_plus_plus']}"
            )

    ckpt = torch.load(ckpt_path, map_location=device, weights_only=True)
    model.load_state_dict(ckpt["model_state"])
    test_metrics = evaluate_model(model, test_ds.samples, vocab, device)

    payload = {
        "model": "Proposed Full Hybrid Framework",
        "device": str(device),
        "epochs": epochs,
        "batch_size": batch_size,
        "lr": lr,
        "alpha": alpha,
        "beta": beta,
        "seed": seed,
        "best_val_cer": best_val_cer,
        "splits": {
            "train": len(train_ds),
            "val": len(val_ds),
            "test": len(test_ds),
        },
        "test_metrics": test_metrics,
        "training_convergence": training_convergence,
    }
    metrics_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"\nSaved best checkpoint -> {ckpt_path}")
    print(f"Saved metrics JSON    -> {metrics_path}")
    print(f"Test Set Results      -> {test_metrics}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Hybrid Rule-Constrained Transformer")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--alpha", type=float, default=0.3)
    parser.add_argument("--beta", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    train(args.csv, args.epochs, args.batch_size, args.lr, args.alpha, args.beta, args.seed)


if __name__ == "__main__":
    main()
