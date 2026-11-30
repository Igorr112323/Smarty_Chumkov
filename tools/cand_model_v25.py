"""V25: candidate-level кросс-энкодер — архитектура.

Отличие от `ce_model_v21.CrossEncoderSpan` (v21–v24): та модель решает задачу пары
«есть ли в документе неподтверждённый фрагмент» и выдаёт риск по CLS документа.
Здесь модель решает задачу кандидата: `[CLS] вопрос [SEP] кандидат [SEP] окно документа [SEP]`
→ один логит «насколько этот кандидат похож на неподтверждённый фрагмент ответа».

Почему это новая информация: в v24 лучший ранжировщик (v11, 37 признаков) и GBDT/RankNet на 50
признаках не видят пару (вопрос, кандидат) напрямую — только лексику кандидата против документа.
Модель здесь читает вопрос и локальный контекст кандидата вместе.

Выход — один логит, поэтому экспорт в ONNX и int8-квантование такие же, как в v21–v24.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import torch
from torch import nn
from transformers import BertConfig, BertModel, BertTokenizerFast

MODEL_DIR = Path(os.environ.get("CAND_MODEL_DIR") or (ROOT / "models/rubert-tiny2"))


class CandidateRanker(nn.Module):
    def __init__(self, encoder: nn.Module, dropout: float = 0.1):
        super().__init__()
        self.encoder = encoder
        hidden = encoder.config.hidden_size
        self.dropout = nn.Dropout(dropout)
        self.score = nn.Linear(hidden, 1)

    def forward(self, input_ids, attention_mask, token_type_ids):
        outputs = self.encoder(input_ids=input_ids, attention_mask=attention_mask,
                               token_type_ids=token_type_ids)
        hidden = self.dropout(outputs.last_hidden_state[:, 0])
        return self.score(hidden).squeeze(-1)


def load_tokenizer(model_dir=None):
    return BertTokenizerFast.from_pretrained(str(Path(model_dir or MODEL_DIR)))


def build_model(use_pretrained=True, seed=21, model_dir=None):
    model_dir = Path(model_dir or MODEL_DIR)
    config = BertConfig.from_pretrained(str(model_dir))
    if use_pretrained and (model_dir / "pytorch_model.bin").exists():
        encoder = BertModel.from_pretrained(str(model_dir), config=config)
    else:
        torch.manual_seed(seed)
        encoder = BertModel(config)
    return CandidateRanker(encoder)
