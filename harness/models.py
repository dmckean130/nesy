"""Model backends: Groq (gpt-oss) and local Hugging Face (Qwen2.5 base / instruct).

All runs use greedy decoding / temperature 0 so results are reproducible.
"""
from __future__ import annotations

import os
import re
import time

from prompts import flatten

MODELS = {
    # short name: (backend, model id)
    "gpt-oss-120b": ("groq", "openai/gpt-oss-120b"),
    "gpt-oss-20b": ("groq", "openai/gpt-oss-20b"),
    "qwen-1.5b-base": ("hf", "Qwen/Qwen2.5-1.5B"),
    "qwen-1.5b-instruct": ("hf", "Qwen/Qwen2.5-1.5B-Instruct"),
}


class GroqModel:
    def __init__(self, model_id: str, reasoning_effort: str = "low", max_tokens: int = 4096):
        from dotenv import load_dotenv
        from groq import Groq
        load_dotenv()
        if not os.environ.get("GROQ_API_KEY"):
            raise RuntimeError("GROQ_API_KEY isn't set. Put it in .env in the nesy folder.")
        self.client = Groq()
        self.model_id = model_id
        self.settings = {"temperature": 0, "reasoning_effort": reasoning_effort,
                         "max_completion_tokens": max_tokens}

    def generate(self, messages: list) -> str:
        import groq
        for attempt in range(10):
            try:
                r = self.client.chat.completions.create(model=self.model_id, messages=messages,
                                                        **self.settings)
                return r.choices[0].message.content or ""
            except groq.RateLimitError as e:
                wait = _retry_after(e) or min(10 * (attempt + 1), 60)
                print(f"    rate limited; waiting {wait:.0f}s")
                time.sleep(wait)
            except (groq.APIConnectionError, groq.InternalServerError) as e:
                print(f"    {type(e).__name__}; retrying in 10s")
                time.sleep(10)
        raise RuntimeError("Groq kept failing after 10 tries.")


def _retry_after(e) -> float | None:
    try:
        v = e.response.headers.get("retry-after")
        return float(v) + 1 if v else None
    except Exception:
        return None


class HFModel:
    def __init__(self, model_id: str, max_new_tokens: int = 96):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        if torch.backends.mps.is_available():
            self.device, dtype = "mps", torch.float16
        elif torch.cuda.is_available():
            self.device, dtype = "cuda", torch.float16
        else:
            self.device, dtype = "cpu", torch.float32
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(model_id)
        self.model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype).to(self.device)
        self.model.eval()
        self.model_id = model_id
        self.chat = "instruct" in model_id.lower()
        self.settings = {"temperature": 0, "do_sample": False, "max_new_tokens": max_new_tokens,
                         "prompt_format": "chat_template" if self.chat else "flattened_text",
                         "device": self.device, "dtype": str(dtype)}

    def generate(self, messages: list) -> str:
        if self.chat:
            text = self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        else:
            text = flatten(messages)
        inputs = self.tok(text, return_tensors="pt").to(self.device)
        with self.torch.no_grad():
            out = self.model.generate(**inputs, do_sample=False, temperature=None, top_p=None, top_k=None,
                                      max_new_tokens=self.settings["max_new_tokens"],
                                      pad_token_id=self.tok.eos_token_id)
        answer = self.tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
        if not self.chat:  # base model keeps going; cut at the next block or the first blank line
            answer = re.split(r"\n\s*###|\n\s*\n", answer.lstrip("\n"))[0]
        return answer.strip()


def load(name: str, **kw):
    backend, model_id = MODELS[name]
    if backend == "groq":
        return GroqModel(model_id, **{k: v for k, v in kw.items() if k == "reasoning_effort"})
    return HFModel(model_id)
