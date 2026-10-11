"""High-level inference runtime for laya System 1 decision models."""
# Ye module Laya ka inference runtime hai: checkpoint/tokenizer load karta hai, questions ko
# model input banata hai, forward pass chalata hai aur typed answers return karta hai.

import json  # Python standard library: checkpoint ka rl_agent_config.json read/write karne ke liye.
import os  # Python standard library: checkpoint paths, files aur HF_TOKEN environment variable ke liye.
import warnings  # Python standard library: invalid calibration values par non-fatal warning dene ke liye.
from typing import Any, Dict, Optional, Union  # Python type hints; runtime ML operations nahi karte.

import numpy as np  # External NumPy library: logits se probabilities aur expected score calculate karne ke liye.
import torch  # External PyTorch library: neural model, tensors, inference mode aur device/GPU management.

from .common import (  # Project ke common.py se model/input/calibration helpers import hote hain.
    QTYPES,
    TEMP_MAX,
    TEMP_MIN,
    amp_dtype,
    build_model,
    build_sequence,
    clamp_temperature,
    collate_items,
    confidence_from_probs,
    render_options,
    temp_bucket,
)


def _fix_tokenizer_config(path: str):
    """Ensure tokenizer_config.json can be loaded across all transformers versions."""
    # Transformers ke expected format se alag config mile toh usse compatible format mein normalize karta hai.
    # Sirf zaroorat padne par file rewrite hoti hai; missing file ya parse/write issue load ko rokta nahi.
    cfg_file = os.path.join(path, "tokenizer", "tokenizer_config.json")
    if not os.path.exists(cfg_file):
        return
    try:
        with open(cfg_file) as f:
            tcfg = json.load(f)
        changed = False
        if tcfg.get("tokenizer_class") in (None, "TokenizersBackend"):
            tcfg["tokenizer_class"] = "PreTrainedTokenizerFast"
            tcfg.pop("backend", None)
            tcfg.pop("is_local", None)
            changed = True
        # Checkpoints built on the mmBERT/Gemma tokenizer store extra_special_tokens as a list;
        # transformers expects a mapping and raises "'list' object has no attribute 'keys'",
        # which makes AutoTokenizer -- and so the whole model -- fail to load.
        extra = tcfg.get("extra_special_tokens")
        if isinstance(extra, list):
            tcfg["extra_special_tokens"] = {"extra_%d" % i: t for i, t in enumerate(extra)}
            changed = True
        if changed:
            with open(cfg_file, "w") as f:
                json.dump(tcfg, f, indent=2)
    except Exception:
        pass


def _verify_compatibility(model: torch.nn.Module, cfg: Dict, weights: Dict[str, torch.Tensor], model_id: str):
    """Verify that the loaded checkpoint weights and config strictly match the expected architecture."""
    # Weights apply karne se pehle checkpoint config aur model architecture ka contract check karta hai.

    # 1. Model banane ke liye zaroori config fields maujood hone chahiye.
    required_cfg = ["encoder", "head_layers"]
    missing_cfg = [k for k in required_cfg if k not in cfg]
    if missing_cfg:
        raise ValueError(
            f"Incompatible model config for {model_id!r}: missing configuration keys {missing_cfg}. "
            f"Ensure this is a valid RL Agent decision model."
        )

    # 2. Checkpoint mein expected encoder aur decision-head parameter groups hone chahiye.
    required_prefixes = ("encoder.", "type_emb.", "scorer.", "act_head.")
    for prefix in required_prefixes:
        if not any(k.startswith(prefix) for k in weights.keys()):
            raise ValueError(
                f"Incompatible model weights for {model_id!r}: checkpoint is missing '{prefix}' parameters. "
                f"Expected an RL Agent decision model with encoder and decision heads."
            )

    # 3. Har model parameter ka checkpoint tensor aur uski exact shape match honi chahiye.
    model_sd = model.state_dict()
    shape_mismatches = []
    missing_keys = []

    for name, param in model.named_parameters():
        if name not in weights:
            missing_keys.append(name)
        elif tuple(weights[name].shape) != tuple(param.shape):
            shape_mismatches.append(f"  - {name}: expected {tuple(param.shape)}, found {tuple(weights[name].shape)}")

    if shape_mismatches:
        err_details = "\n".join(shape_mismatches[:5])
        if len(shape_mismatches) > 5:
            err_details += f"\n  ... and {len(shape_mismatches) - 5} more mismatched layers."
        raise ValueError(
            f"Model architecture mismatch for {model_id!r}:\n{err_details}\n"
            f"The checkpoint weights do not match the configured model architecture."
        )

    if missing_keys:
        raise ValueError(
            f"Model weights incomplete for {model_id!r}: missing {len(missing_keys)} parameter tensors "
            f"(e.g. {missing_keys[:3]})."
        )


class Agent:
    """System 1 decision model runtime: fast, non-autoregressive, calibrated decisions."""

    # Agent ek loaded checkpoint ka runtime handle hai; iski predict()/system_one() methods inference chalati hain.
    def __init__(
        self,
        model_id_or_path: str = "convaiinnovations/laya",
        device: Optional[str] = None,
        token: Optional[str] = None,
        subfolder: Optional[str] = None,
    ):
        """Load a Laya checkpoint.

        `subfolder` selects one checkpoint from a repo that bundles several, e.g.
        `Agent("convaiinnovations/laya", subfolder="multilingual")`. Only that subfolder is
        downloaded, so bundling does not cost every user the whole family.
        """
        from safetensors.torch import load_file  # External safetensors package: model.safetensors tensors ko load karta hai.
        from transformers import AutoTokenizer  # External Hugging Face Transformers package: checkpoint ka tokenizer load karta hai.
        try:
            from transformers.initialization import no_init_weights  # Transformers version ke init context mein random weights skip karta hai.
        except ImportError:  # Transformers 4.x
            from transformers.modeling_utils import no_init_weights  # Isi helper ka alternate import path, version compatibility ke liye.

        # Pehle local directory assume karte hain; agar woh nahi mili toh input ko Hub repo ID maana jayega.
        model_dir = model_id_or_path
        if not os.path.exists(model_dir):
            # Path jaisa input diya gaya ho par exist na kare, toh typo ko Hub repo ID samajhkar download na karein.
            if model_id_or_path.startswith(("/", "./", "../")) or os.path.isabs(model_id_or_path):
                raise FileNotFoundError(
                    f"Local model path not found: {model_id_or_path!r}. "
                    f"Check that the directory exists and that training saved the model successfully."
                )
            from huggingface_hub import snapshot_download  # External Hugging Face Hub package: repo files local cache mein download karta hai.

            # Sirf is checkpoint ki config, weights, tokenizer aur encoder files download karo;
            # repo ke sibling checkpoints download karke extra storage/bandwidth na lo.
            prefix = f"{subfolder}/" if subfolder else ""
            kw = {
                "token": token or os.environ.get("HF_TOKEN"),
                "allow_patterns": [prefix + name for name in (
                    "rl_agent_config.json", "model.safetensors", "tokenizer/*", "encoder/*",
                )],
            }
            model_dir = snapshot_download(model_id_or_path, **kw)

        # Bundled repo mein requested model ki subdirectory tak path le jao.
        if subfolder:
            model_dir = os.path.join(model_dir, subfolder)
            if not os.path.isdir(model_dir):
                raise FileNotFoundError(
                    f"Subfolder {subfolder!r} not found in {model_id_or_path!r}."
                )

        # Tokenizer load karne se pehle known config-format differences repair karo.
        _fix_tokenizer_config(model_dir)

        cfg_path = os.path.join(model_dir, "rl_agent_config.json")
        if not os.path.exists(cfg_path):
            raise FileNotFoundError(
                f"Incompatible model: {model_id_or_path!r} does not contain 'rl_agent_config.json'. "
                f"That file ships with the weights of a Laya checkpoint, so load one of those "
                f"(e.g. 'convaiinnovations/laya') or a directory your own training run wrote."
            )

        with open(cfg_path) as f:
            self.cfg = json.load(f)  # JSON config ab Python dict hai: architecture, lengths, temperature, encoder ID, etc.

        weights_path = os.path.join(model_dir, "model.safetensors")
        if not os.path.exists(weights_path):
            raise FileNotFoundError(
                f"Incompatible model: 'model.safetensors' not found in {model_id_or_path!r}."
            )

        # 1. Requested device available hai toh use karo; warna automatic selection CUDA -> MPS -> CPU.
        if device is not None:
            target_device = torch.device(device)
            if target_device.type == "cuda" and not torch.cuda.is_available():
                print("Warning: CUDA requested but not available. Falling back to CPU.")
                self.device = torch.device("cpu")
            elif target_device.type == "mps" and not (hasattr(torch.backends, "mps") and torch.backends.mps.is_available()):
                print("Warning: MPS requested but not available. Falling back to CPU.")
                self.device = torch.device("cpu")
            else:
                self.device = target_device
        else:
            if torch.cuda.is_available():
                self.device = torch.device("cuda")
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                self.device = torch.device("mps")
            else:
                self.device = torch.device("cpu")

        # Checkpoint ke bundled tokenizer ko prefer karo; warna config mein diye encoder ID se tokenizer fetch karo.
        tok_dir = os.path.join(model_dir, "tokenizer")
        self.tok = AutoTokenizer.from_pretrained(tok_dir if os.path.exists(tok_dir) else self.cfg.get("encoder"))

        # Model architecture banane ke liye optional local encoder config/weights directory.
        enc_dir = os.path.join(model_dir, "encoder")
        # Checkpoint baad mein saare trained parameters dega, isliye initial random weights banana wasteful hai.
        with no_init_weights():
            self.model = build_model(self.cfg, encoder_dir=enc_dir if os.path.exists(enc_dir) else None,
                                     pretrained=False)

        # Safetensors file ko tensors mein load karo, architecture ke saath validate karo, phir strict load karo.
        weights = load_file(weights_path)
        _verify_compatibility(self.model, self.cfg, weights, model_id_or_path)

        self.model.load_state_dict(weights, strict=True)

        # ModernBERT's reference_compile defaults to "auto" and will torch.compile the encoder.
        # That is a loss for the batch sizes Laya runs (a handful of questions per call) and can
        # hang on some platforms, so keep the eager path.
        try:
            self.model.encoder.config.reference_compile = False
        except Exception:
            pass

        # Raw calibration values inspection ke liye rakhte hain, par inference mein bounded temperatures hi apply hote hain.
        self.temperature_raw = self.cfg.get("temperature", [1.0, 1.0, 1.0])
        self.temperature_by_options_raw = self.cfg.get("temperature_by_options", {})
        self.temperature = [clamp_temperature(t) for t in self.temperature_raw]
        self.temperature_by_options = {k: clamp_temperature(v)
                                       for k, v in self.temperature_by_options_raw.items()}
        # Har raw temperature ko applied/clamped value se compare karke invalid entries ki diagnostic banate hain.
        entries = [(k, v, self.temperature_by_options[k]) for k, v in self.temperature_by_options_raw.items()]
        entries += [("temperature[%d]" % i, t, self.temperature[i]) for i, t in enumerate(self.temperature_raw)]
        rejected = []
        for name, raw, applied in entries:
            try:
                if float(raw) == applied:
                    continue
            except (TypeError, ValueError):
                # Invalid entries already have a neutral fallback; diagnostics must not
                # repeat the failed conversion or prevent the checkpoint from loading.
                pass
            rejected.append("%s=%r -> %g" % (name, raw, applied))
        if rejected:
            warnings.warn(
                "laya: this checkpoint ships invalid temperatures or values outside [%g, %g]; "
                "using %s. Treat confidence from the affected entries as uncalibrated."
                % (TEMP_MIN, TEMP_MAX, ", ".join(rejected)),
                RuntimeWarning, stacklevel=2)
        # Checkpoint ki mixed-precision preference padho; hardware ke hisaab se neeche override ho sakti hai.
        self.dtype = amp_dtype(self.cfg.get("amp_dtype", "fp16"))

        if self.device.type == "cuda" and torch.cuda.get_device_capability(self.device)[0] < 8:
            self.dtype = torch.float16
        elif self.device.type in ("cpu", "mps"):
            self.dtype = torch.float32

        # 2. Model ko selected device par rakho aur eval mode set karo; placement fail ho toh CPU fallback.
        fell_back_from = fell_back_why = None
        try:
            self.model.to(self.device).eval()
        except (RuntimeError, torch.cuda.OutOfMemoryError) as e:
            if self.device.type != "cpu":
                # Record what actually went wrong: the reason matters more than the symptom,
                # and it is the only place the underlying exception is ever surfaced.
                fell_back_from, fell_back_why = self.device, e
                self.device = torch.device("cpu")
                self.dtype = torch.float32
                self.model.to(self.device).eval()
            else:
                raise e

        if fell_back_from is not None:
            print(
                "\n[laya] Warning: could not place the model on %s, so it is running on CPU.\n"
                "  Reason: %s\n"
                "  Inference will be roughly 10-15x slower (~200-500 ms rather than ~35 ms).\n"
                "  If this is a newer NVIDIA GPU (Blackwell / RTX 50-series), your PyTorch build\n"
                "  may not support its CUDA architecture:\n"
                "    pip install --pre torch --index-url https://download.pytorch.org/whl/nightly/cu128\n"
                "  See https://pytorch.org/get-started/locally/\n"
                % (fell_back_from, fell_back_why), flush=True)

    @staticmethod
    def _check_question(qid: str, qdef: Any) -> None:
        """Reject a question that cannot be answered, naming it and what to fix.

        `render_options` reads `criteria` in the shape the question's type expects and the decision
        head needs at least one option, so a malformed definition used to surface from three frames
        down as something that names neither the question nor the problem: `AttributeError:
        'NoneType' object has no attribute 'items'`, `KeyError: 'bool'`, or a `selected index k out
        of range` raised inside the model for a question that ended up with no options at all.
        """
        # Forward pass se pehle question ka type, instructions aur criteria shape validate karo.
        # Error mein qid aata hai, taaki caller ko malformed question jaldi mil jaye.
        if not isinstance(qdef, dict):
            raise ValueError("question %r: definition must be a dict, got %s"
                             % (qid, type(qdef).__name__))
        t = qdef.get("type")
        if t not in QTYPES:
            raise ValueError("question %r: unknown type %r; use one of %s" % (qid, t, sorted(QTYPES)))
        if "instructions" not in qdef:
            raise ValueError("question %r: no 'instructions'; add the text the model should answer" % (qid,))
        crit = qdef.get("criteria")
        if t == "choice":
            if not isinstance(crit, (dict, list)):
                raise ValueError("question %r: a choice question takes 'criteria' as a dict of "
                                 "label -> description, or a list of labels" % (qid,))
            if not crit:
                raise ValueError("question %r: a choice question needs at least one criterion" % (qid,))
        elif t == "score":
            if not isinstance(crit, list):
                raise ValueError("question %r: a score question takes 'criteria' as a list of level "
                                 "descriptions, index 0 first" % (qid,))
            if not crit:
                raise ValueError("question %r: a score question needs at least one level" % (qid,))
        elif crit is not None and not isinstance(crit, dict):
            raise ValueError("question %r: a noul question takes 'criteria' as a dict with optional "
                             "'true'/'false' descriptions, or omits it" % (qid,))

    @staticmethod
    def _to_internal(qdef: Dict) -> Dict:
        # Public schema ko compact internal keys (t/ins/crit) mein normalize karta hai.
        t = qdef["type"]
        crit = qdef.get("criteria")
        if t == "choice" and isinstance(crit, list):
            # Choice labels ki list ko label -> no-description dict mein badlo.
            crit = {c: None for c in crit}
        elif t == "noul" and isinstance(crit, dict):
            # True/False jaise keys ko lowercase strings banao, jo render_options() expect karta hai.
            crit = {str(k).lower(): v for k, v in crit.items()}
        ins = qdef["instructions"]
        if not isinstance(ins, str):
            # Instructions structured data hon toh tokenizer ko dene layak JSON text banao.
            ins = json.dumps(ins)
        return {"t": t, "ins": ins, "crit": crit}

    @torch.no_grad()
    def system_one(self, state: Union[str, dict, list], questions: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Evaluate typed questions across state in a single, parallel forward pass.

        Args:
            state: Text string, JSON dict, or conversation turn list.
            questions: Dictionary mapping question_id -> question definition.
                - choice: {"type": "choice", "instructions": "...", "criteria": {"optA": "...", ...}}
                - score:  {"type": "score",  "instructions": "...", "criteria": ["lvl0", "lvl1", ...]}
                - noul:   {"type": "noul",   "instructions": "...", "criteria": {"true": "...", "false": "..."}}

        Returns:
            Dictionary with answers, probabilities, calibrated confidence, and token usage.
            Empty questions return empty answers and zero token usage without tokenization
            or a model forward pass.
        """
        # Ye public inference method hai; no_grad decorator gradients disable karke inference memory bachata hai.
        ids = list(questions.keys())
        if not ids:
            # Agar questions empty hain, toh inference skip kar do.
            return {
                "model": "laya-rl-agent",
                "answers": {},
                "usage": {"input_tokens": 0, "output_tokens": 0},
            }
        # Checkpoint config se token limits lo; fallback values purane/incomplete configs ke liye hain.
        items = []
        max_len = self.cfg.get("max_len", 512)
        head_max_len = self.cfg.get("head_max_len", 192)

        # Har question validate/normalize hota hai, phir build_sequence uska token sequence aur option marker positions banata hai.
        for qid in ids:
            self._check_question(qid, questions[qid])
            q = self._to_internal(questions[qid])
            seq, markers = build_sequence(self.tok, state, q, max_len, head_max_len)
            if len(markers) != len(render_options(q)):
                raise ValueError("question %r options exceed head_max_len=%d" % (qid, head_max_len))
            # qtype integer model ko batata hai ki yeh choice, score, ya noul question hai.
            items.append({"ids": seq, "markers": markers, "qtype": QTYPES[q["t"]]})

        # Variable-length sequences ko padded tensors mein convert karo; attention mask padding ko identify karta hai.
        b = collate_items([items], self.tok.pad_token_id)
        # Mixed precision sirf CUDA par enable; CPU/MPS is call mein normal precision use karte hain.
        use_amp = self.device.type == "cuda"

        try:
            # PyTorch autocast supported GPU dtype use karta hai; model option logits aur action logits deta hai.
            with torch.autocast(device_type=self.device.type, dtype=self.dtype, enabled=use_amp):
                logits, act = self.model(
                    b["input_ids"].to(self.device),
                    b["attention_mask"].to(self.device),
                    b["marker_pos"].to(self.device),
                    b["marker_mask"].to(self.device),
                    b["qtype"].to(self.device),
                )
        except (RuntimeError, torch.cuda.OutOfMemoryError) as e:
            if self.device.type != "cpu" and ("memory" in str(e).lower() or "cuda" in str(e).lower()):
                # Inference ke dauran GPU memory/CUDA failure ho toh CPU par dobara forward pass chalao.
                print("Warning: GPU memory exceeded during inference. Falling back to CPU...")
                self.device = torch.device("cpu")
                self.dtype = torch.float32
                self.model.to(self.device)
                logits, act = self.model(
                    b["input_ids"].to(self.device),
                    b["attention_mask"].to(self.device),
                    b["marker_pos"].to(self.device),
                    b["marker_mask"].to(self.device),
                    b["qtype"].to(self.device),
                )
            else:
                raise e

        # Torch outputs ko CPU NumPy arrays mein lao; logits raw option scores hain, probabilities nahi.
        logits = logits.float().cpu().numpy()
        # Action head ka softmax action classes ki probabilities banata hai.
        act = torch.softmax(act.float(), -1).cpu().numpy()

        answers = {}
        n_tokens = int(b["attention_mask"].sum())

        # Har question ke logits ko us question type/options count ki temperature se calibrate karke probabilities banao.
        for r, qid in enumerate(ids):
            q = self._to_internal(questions[qid])
            k = len(items[r]["markers"])
            qt = QTYPES[q["t"]]
            t_scale = self.temperature_by_options.get(temp_bucket(qt, k), self.temperature[qt])
            z = logits[r, :k] / t_scale
            p = np.exp(z - z.max())
            p = p / p.sum()

            # Entropy-based confidence; action probability alag action head se aati hai.
            conf_score = round(confidence_from_probs(p, k), 4)
            ext = {"act_probability": round(float(act[r, 0]), 4)}

            if q["t"] == "choice":
                # Choice mein maximum probability wala label winner hai; full distribution bhi return hoti hai.
                keys = list(q["crit"].keys())
                answers[qid] = {
                    "type": "choice",
                    "choice": keys[int(p.argmax())],
                    "probabilities": {kk: round(float(v), 4) for kk, v in zip(keys, p)},
                    "confidence": conf_score,
                    "action": ext,
                }
            elif q["t"] == "score":
                # Score output hard argmax nahi: level indices ka probability-weighted expected value hai.
                exp_score = float((np.arange(k) * p).sum())
                answers[qid] = {
                    "type": "score",
                    "score": round(exp_score, 4),
                    "legend": {str(i): c for i, c in enumerate(q["crit"])},
                    "probabilities": {str(i): round(float(v), 4) for i, v in enumerate(p)},
                    "confidence": conf_score,
                    "action": ext,
                }
            else:
                # render_options() mein index 0=false, index 1=true; noul field true ki probability rakhta hai.
                answers[qid] = {
                    "type": "noul",
                    "noul": round(float(p[1]), 4),
                    "confidence": round(max(float(p[1]), 1.0 - float(p[1])), 4),
                    "action": ext,
                }

        # Public response: per-question answers aur padded batch mein non-padding input token count.
        return {
            "model": "laya-rl-agent",
            "answers": answers,
            "usage": {"input_tokens": n_tokens, "output_tokens": 0},
        }

    def __enter__(self):
        # `with Agent(...) as agent:` use karne par context ke andar yahi Agent object milta hai.
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        # Context end par model reference hatao aur available accelerator cache release karne ki koshish karo.
        if hasattr(self, "model") and self.model is not None:
            del self.model
            self.model = None
        try:
            import gc  # Python standard library: unreachable Python objects collect karne ke liye.
            gc.collect()
            import torch  # Local import taaki cleanup path torch availability/errors ko safely handle kare.
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass
        return False

    predict = system_one  # Convenient public alias: Agent.predict(...) == Agent.system_one(...).


RLAgent = Agent  # Backward-compatible/alternate public name; nayi class nahi, wahi Agent class hai.


def load(model_id_or_path: str = "convaiinnovations/laya", device: Optional[str] = None,
         token: Optional[str] = None, subfolder: Optional[str] = None) -> Agent:
    """Load a Laya agent.

    `subfolder` picks one checkpoint out of a repo that bundles several:

        laya.load("convaiinnovations/laya")                           # English (repo root)
        laya.load("convaiinnovations/laya", subfolder="multilingual")
    """
    # Short public factory used as `laya.load(...)`; actual initialization Agent constructor karta hai.
    return Agent(model_id_or_path, device=device, token=token, subfolder=subfolder)
