from __future__ import annotations

from collections import Counter


def _tokenize(text: str) -> list[str]:
    cleaned = "".join(ch.lower() if ch.isalnum() or ch.isspace() else " " for ch in text)
    return [tok for tok in cleaned.split() if tok]


def _ngrams(tokens: list[str], n: int = 3) -> set[tuple[str, ...]]:
    if len(tokens) < n:
        return set()
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


class ResponseDetector:
    def ai_probability(self, text: str) -> float:
        tokens = _tokenize(text)
        if not tokens:
            return 0.0

        unique_ratio = len(set(tokens)) / len(tokens)
        buzzwords = {"synergy", "leverage", "innovative", "impactful", "excellence", "optimize", "robust"}
        buzzword_hits = sum(1 for tok in tokens if tok in buzzwords)
        freq = Counter(tokens)
        top_repeat_ratio = freq.most_common(1)[0][1] / len(tokens)

        score = 0.15
        score += max(0.0, 0.35 - unique_ratio)
        score += min(0.25, buzzword_hits * 0.04)
        score += max(0.0, top_repeat_ratio - 0.08)
        return max(0.0, min(1.0, score))

    def copy_probability(self, text: str, corpus_texts: list[str]) -> float:
        base_tokens = _tokenize(text)
        base_ngrams = _ngrams(base_tokens, 3)
        if not base_ngrams:
            return 0.0

        max_similarity = 0.0
        for item in corpus_texts:
            if item == text:
                continue
            other_ngrams = _ngrams(_tokenize(item), 3)
            if not other_ngrams:
                continue
            inter = len(base_ngrams & other_ngrams)
            union = len(base_ngrams | other_ngrams)
            similarity = inter / union if union else 0.0
            if similarity > max_similarity:
                max_similarity = similarity

        return max(0.0, min(1.0, max_similarity))

    def detect(self, text: str, corpus_texts: list[str]) -> tuple[float, float, list[str]]:
        ai_prob = self.ai_probability(text)
        copy_prob = self.copy_probability(text, corpus_texts)

        flags: list[str] = []
        if ai_prob >= 0.65:
            flags.append("high_ai_likelihood")
        if copy_prob >= 0.6:
            flags.append("high_similarity_with_other_answers")
        if not flags:
            flags.append("no_strong_risk_signal")

        return ai_prob, copy_prob, flags
