import os
from langdetect import detect, DetectorFactory
from services.translation_service import translate_text as _svc_translate, translate_batch as _svc_batch

DetectorFactory.seed = 0

SUPPORTED_LANGUAGES = {
    'en': 'english',
    'hi': 'hindi',
    'kn': 'kannada'
}

def detect_language(text):
    try:
        lang = detect(text)
        if lang == "kn":
            return "kn"
        if lang == "hi":
            return "hi"
        return "en"
    except:
        return "en"

def translate_text(text, target_lang='en'):
    """Translate text using high-performance service with Gemini 3.8 Flash."""
    mapping = {'english': 'en', 'hindi': 'hi', 'kannada': 'kn'}
    target_lang = mapping.get(str(target_lang).lower(), str(target_lang).lower())

    if not text or target_lang in ('en', 'english'):
        return text

    return _svc_translate(text, target_lang)

def translate_batch(texts_dict, target_lang='en'):
    """Translate batch of texts using fast JSON prompt."""
    mapping = {'english': 'en', 'hindi': 'hi', 'kannada': 'kn'}
    target_lang = mapping.get(str(target_lang).lower(), str(target_lang).lower())

    if not texts_dict or target_lang in ('en', 'english'):
        return texts_dict

    return _svc_batch(texts_dict, target_lang)
