import logging
import os

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

QUESTIONS = {
    "off_topic": {
        "type": "noul",
        "instructions": (
            "Is this message off-topic, unrelated to this store's products, cart, "
            "orders, reviews, policies, or operations?"
        ),
    },
    "domain": {
        "type": "choice",
        "instructions": "Route this message to the store domain it belongs to.",
        "criteria": {
            "product_discovery": (
                "Browsing or searching products, product details, sizes, stock, "
                "recommendations"
            ),
            "cart_and_checkout": (
                "Viewing, adding or removing cart items, placing an order, checkout"
            ),
            "order_management": (
                "Order history, order status, tracking, delivery of past orders"
            ),
            "reviews_and_ratings": "Reading or writing product reviews and ratings",
            "store_policy_faq": (
                "Returns, exchanges, refunds, shipping policy, payment methods, "
                "warranties, store hours"
            ),
            "admin_analytics": (
                "Store revenue, sales metrics, top-selling products, inventory "
                "and low-stock alerts"
            ),
            "other": "Anything not related to the store",
        },
    },
}


def _env_flag(name: str, default: str = "true") -> bool:
    return os.getenv(name, default).strip().lower() not in {"0", "false", "no", "off"}


def _env_threshold() -> float:
    raw = os.getenv("LAYA_CONFIDENCE_THRESHOLD", "0.80")
    try:
        return float(raw)
    except ValueError:
        logger.warning("Invalid LAYA_CONFIDENCE_THRESHOLD %r, using 0.80", raw)
        return 0.80


class LayaIntentRouter:
    def __init__(self) -> None:
        self._agent = None
        self.enabled = False
        self.threshold = _env_threshold()
        self.load_error: str | None = None

    @property
    def loaded(self) -> bool:
        return self._agent is not None

    def load(self) -> None:
        self.threshold = _env_threshold()
        if not _env_flag("ENABLE_LAYA_ROUTER"):
            self.enabled = False
            self.load_error = "disabled via ENABLE_LAYA_ROUTER"
            logger.info("Laya router disabled via ENABLE_LAYA_ROUTER")
            return
        if self._agent is not None:
            self.enabled = True
            return
        try:
            import laya

            model_path = os.getenv("LAYA_MODEL_PATH", "convaiinnovations/laya")
            device = os.getenv("LAYA_DEVICE")
            try:
                self._agent = (
                    laya.Agent(model_path, device=device)
                    if device
                    else laya.Agent(model_path)
                )
            except TypeError:
                self._agent = laya.Agent(model_path)
            self.enabled = True
            self.load_error = None
            logger.info("Laya router loaded checkpoint %s", model_path)
        except Exception as exc:
            self._agent = None
            self.enabled = False
            self.load_error = str(exc)
            logger.warning(
                "Laya router failed to load, falling back to pass-through: %s", exc
            )

    def release(self) -> None:
        self._agent = None
        self.enabled = False

    def predict(self, query: str) -> tuple[bool | None, str | None, float | None]:
        if not self.enabled or self._agent is None:
            return None, None, None
        try:
            out = self._agent.predict(query, QUESTIONS)
            answers = out.get("answers", {})
            off_topic = answers.get("off_topic", {})
            domain = answers.get("domain", {})
            off_topic_prob = off_topic.get("noul")
            confidence = domain.get("answer_confidence", domain.get("confidence"))
            intent = domain.get("choice")
            if off_topic_prob is None or intent is None:
                return None, None, None
            confident_other = (
                intent == "other" and float(confidence or 0.0) >= self.threshold
            )
            if float(off_topic_prob) >= self.threshold or confident_other:
                return False, str(intent), float(confidence or 0.0)
            return True, str(intent), float(confidence or 0.0)
        except Exception as exc:
            logger.warning(
                "Laya router prediction failed, falling back to pass-through: %s", exc
            )
            self.enabled = False
            return None, None, None


laya_router = LayaIntentRouter()
