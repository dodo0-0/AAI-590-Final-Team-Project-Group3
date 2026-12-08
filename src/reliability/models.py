"""Sequence and row-level neural baselines for O-RAN radio intrusion detection.

All models enforce strict padding invariance over variable-length windows
(1..10 reports) and return one raw attack logit per window.
"""

from __future__ import annotations

import torch
from torch import nn
from torch.nn.utils.rnn import pack_padded_sequence

try:
    from .model_interface import CANONICAL_FEATURES
except ImportError:
    from model_interface import CANONICAL_FEATURES


def _sequence_mask(lengths: torch.Tensor, max_len: int) -> torch.Tensor:
    """Return boolean mask (B, T) where True marks valid positions 0..lengths[i]-1."""
    if lengths.ndim != 1 or torch.any(lengths < 1) or torch.any(lengths > max_len):
        raise ValueError("Invalid sequence lengths")
    positions = torch.arange(max_len, device=lengths.device).unsqueeze(0)
    return positions < lengths.unsqueeze(1)


class GRUBinaryClassifier(nn.Module):
    """Unidirectional GRU -> raw attack logit with packed variable-length handling."""

    def __init__(
        self,
        input_size: int = len(CANONICAL_FEATURES),
        hidden_size: int = 32,
        layers: int = 1,
        dropout: float = 0.0,
    ):
        super().__init__()
        self.input_size = input_size
        self.hidden_size = hidden_size
        self.layers = layers
        self.dropout_rate = dropout
        self.gru = nn.GRU(
            input_size,
            hidden_size,
            num_layers=layers,
            dropout=dropout if layers > 1 else 0.0,
            batch_first=True,
            bidirectional=False,
        )
        self.dropout = nn.Dropout(dropout)
        self.output = nn.Linear(hidden_size, 1)

    def forward(self, x: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        _sequence_mask(lengths, x.shape[1])
        packed = pack_padded_sequence(x, lengths.cpu(), batch_first=True, enforce_sorted=False)
        _, hidden = self.gru(packed)
        return self.output(self.dropout(hidden[-1])).squeeze(-1)


class _CausalConvBlock(nn.Module):
    """Left-padded 1D convolution block that never mixes future or padded steps."""

    def __init__(self, in_channels: int, out_channels: int, kernel_size: int, dilation: int, dropout: float):
        super().__init__()
        self.left_pad = (kernel_size - 1) * dilation
        self.conv = nn.Conv1d(in_channels, out_channels, kernel_size, dilation=dilation)
        self.act = nn.ReLU()
        self.drop = nn.Dropout(dropout)
        self.residual = nn.Conv1d(in_channels, out_channels, 1) if in_channels != out_channels else nn.Identity()

    def forward(self, h: torch.Tensor, mask_bt: torch.Tensor) -> torch.Tensor:
        # h: (B, C, T), mask_bt: (B, T) bool
        masked_h = h * mask_bt.unsqueeze(1).to(h.dtype)
        padded = nn.functional.pad(masked_h, (self.left_pad, 0))
        out = self.drop(self.act(self.conv(padded))) + self.residual(masked_h)
        return out * mask_bt.unsqueeze(1).to(out.dtype)


class TCNBinaryClassifier(nn.Module):
    """Causal dilated 1D TCN -> masked temporal average pooling -> raw attack logit."""

    def __init__(
        self,
        input_size: int = len(CANONICAL_FEATURES),
        hidden_size: int = 32,
        layers: int = 2,
        kernel_size: int = 3,
        dropout: float = 0.2,
    ):
        super().__init__()
        self.input_size = input_size
        self.hidden_size = hidden_size
        self.layers = layers
        self.kernel_size = kernel_size
        self.dropout_rate = dropout

        blocks = []
        in_ch = input_size
        for layer_idx in range(layers):
            blocks.append(
                _CausalConvBlock(
                    in_channels=in_ch,
                    out_channels=hidden_size,
                    kernel_size=kernel_size,
                    dilation=2**layer_idx,
                    dropout=dropout,
                )
            )
            in_ch = hidden_size
        self.blocks = nn.ModuleList(blocks)
        self.head = nn.Linear(hidden_size, 1)

    def forward(self, x: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        mask = _sequence_mask(lengths, x.shape[1])
        h = x.transpose(1, 2)  # (B, F, T)
        for block in self.blocks:
            h = block(h, mask)
        mask_f = mask.unsqueeze(1).to(h.dtype)
        pooled = (h * mask_f).sum(dim=2) / lengths.to(h.dtype).unsqueeze(1)
        return self.head(pooled).squeeze(-1)


class RowMeanLinearClassifier(nn.Module):
    """Order-free row-level linear/logistic baseline averaged across valid reports.

    Provides an interpretable non-sequential reference aligned with EP-6
    report-mean window aggregation.
    """

    def __init__(self, input_size: int = len(CANONICAL_FEATURES), dropout: float = 0.0):
        super().__init__()
        self.input_size = input_size
        self.dropout_rate = dropout
        self.drop = nn.Dropout(dropout)
        self.linear = nn.Linear(input_size, 1)

    def forward(self, x: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        mask = _sequence_mask(lengths, x.shape[1])
        masked_x = x * mask.unsqueeze(-1).to(x.dtype)
        per_report = self.linear(self.drop(masked_x)).squeeze(-1)  # (B, T)
        mask_f = mask.to(per_report.dtype)
        return (per_report * mask_f).sum(dim=1) / lengths.to(per_report.dtype)


def build_model(
    model_type: str,
    *,
    input_size: int = len(CANONICAL_FEATURES),
    hidden_size: int = 32,
    layers: int = 1,
    dropout: float = 0.0,
) -> nn.Module:
    """Instantiate a supported sequence or row-level baseline classifier."""
    kind = model_type.lower()
    if kind == "gru":
        return GRUBinaryClassifier(input_size=input_size, hidden_size=hidden_size, layers=layers, dropout=dropout)
    if kind == "tcn":
        return TCNBinaryClassifier(input_size=input_size, hidden_size=hidden_size, layers=max(layers, 2), dropout=dropout)
    if kind == "row_linear":
        return RowMeanLinearClassifier(input_size=input_size, dropout=dropout)
    raise ValueError(f"Unsupported model_type: {model_type}")
