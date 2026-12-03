import logging
import threading
from pathlib import Path
from typing import List, Tuple

from src.core.errors import InvalidImageError, ModelNotAvailableError

logger = logging.getLogger(__name__)


class VisionService:
    """TensorFlow CNN classifier. TensorFlow is imported lazily so the API can start
    (and be tested) without loading the model until the first prediction."""

    def __init__(self, model_path: Path, class_labels: List[str], image_size: int = 256):
        self._model_path = Path(model_path)
        self._labels = class_labels
        self._size = image_size
        self._model = None
        self._lock = threading.Lock()  # Keras predict is not guaranteed thread-safe

    def _load_model(self):
        if self._model is not None:
            return
        if not self._model_path.exists():
            raise ModelNotAvailableError(
                f"Model file not found: {self._model_path}. Place your trained model there."
            )
        try:
            import tensorflow as tf
            logger.info("Loading TensorFlow model from %s", self._model_path)
            self._model = tf.keras.models.load_model(str(self._model_path))
        except Exception as exc:  # corrupt file, version mismatch, ...
            raise ModelNotAvailableError(f"Could not load model: {exc}") from exc

    def predict(self, image_path: str) -> Tuple[str, float]:
        """Return (class_label, confidence) for an image file."""
        import numpy as np
        from tensorflow.keras.preprocessing.image import img_to_array, load_img

        with self._lock:
            self._load_model()
            try:
                img = load_img(image_path, target_size=(self._size, self._size))
                arr = np.expand_dims(img_to_array(img) / 255.0, axis=0)
            except Exception as exc:
                raise InvalidImageError(f"Cannot read image: {exc}") from exc
            prediction = self._model.predict(arr, verbose=0)
        idx = int(np.argmax(prediction))
        return self._labels[idx], float(prediction[0][idx])
