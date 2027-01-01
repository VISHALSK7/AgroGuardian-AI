"""
AgroGuardian AI - Translation Service (Production High-Performance)
Supports full text translation for chatbot + API responses with multi-model fallback
and fast structured batch translation.
"""

import os
import time
import json
from utils.logger import get_logger
from config import get_config

log = get_logger("service.translation")
cfg = get_config()

# Multi-model fallback list to guarantee 0 quota interruptions
GEMINI_MODELS = [
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite-preview",
    "gemini-2.5-flash",
    "gemini-flash-latest",
    "gemini-3.5-flash",
]

# In-memory translation cache to avoid duplicate API calls
_TRANSLATION_CACHE = {}

# Local quick dictionary for instant UI terms (correct UTF-8 Kannada/Hindi)
TRANSLATIONS = {
    "hi": {
        "Note: Extremely low confidence disease detection. The uploaded image structure lies outside the trained dataset distribution. Please verify crop selection.": "सूचना: अत्यधिक कम विश्वसनीयता वाला रोग पता चला है। अपलोड की गई छवि का स्वरूप प्रशिक्षित डेटासेट से बाहर है। कृपया चुनी गई फसल की पुष्टि करें।",
        "Note: Moderate confidence disease detection. We recommend cross-referencing with local agricultural guides.": "सूचना: मध्यम विश्वसनीयता वाला रोग पता चला है। हम स्थानीय कृषि मार्गदर्शिकाओं से मिलान करने की सलाह देते हैं।",
        "Secondary Possibility:": "द्वितीयक संभावना:",
        "Visual markers show slight overlapping characteristics with this secondary condition.": "दृश्य लक्षण इस द्वितीयक स्थिति के साथ हल्का ओवरलैप दिखाते हैं।",
        "Black Rot": "ब्लैक रॉट (काला सड़न)",
        "Cedar Apple Rust": "देवदार सेब का जंग",
        "Apple Scab": "सेब का पपड़ी रोग (स्कैब)",
        "Common Rust": "सामान्य जंग (रस्ट)",
        "Northern Leaf Blight": "उत्तरी पत्ती झुलसा",
        "Cercospora Leaf Spot": "सर्कोस्पोरा पत्ती धब्बा",
        "Esca (Black Measles)": "एस्का (काला खसरा)",
        "Leaf Blight (Isariopsis Clavispora)": "पत्ती झुलसा",
        "Anthracnose": "एंथ्रेक्नोज (श्याम वर्ण)",
        "Bacterial Canker": "जीवाणु कैंकर",
        "Die Back": "डाई बैक (शाखाओं का सूखना)",
        "Powdery Mildew": "चूर्णिल फफूंद (पाउडरी मिल्ड्यू)",
        "Sooty Mould": "काली फफूंद (सूटी मोल्ड)",

        "Low": "\u0928\u093f\u092e\u094d\u0928",
        "Medium": "\u092e\u0927\u094d\u092f\u092e",
        "High": "\u0909\u091a\u094d\u091a",
        "Critical": "\u0917\u0902\u092d\u0940\u0930",
        "Healthy": "\u0938\u094d\u0935\u0938\u094d\u0925",
        "Apple": "\u0938\u0947\u092c",
        "Corn": "\u092e\u0915\u094d\u0915\u093e",
        "Grape": "\u0905\u0902\u0917\u0942\u0930",
        "Grapes": "\u0905\u0902\u0917\u0942\u0930",
        "Mango": "\u0906\u092e",
        "Apple Scab": "\u0938\u0947\u092c \u0915\u093e \u0916\u0941\u0930\u0926\u0930\u093e \u0930\u094b\u0917",
        "Fire Blight": "\u0905\u0917\u094d\u0928\u093f\u0926\u093e\u0939 \u0930\u094b\u0917",
        "Corn Common Rust": "\u092e\u0915\u094d\u0915\u0947 \u0915\u093e \u0938\u093e\u0927\u093e\u0930\u0923 \u091c\u0902\u0917",
        "Grape Downy Mildew": "\u0905\u0902\u0917\u0942\u0930 \u0915\u093e \u0921\u093e\u0909\u0928\u0940 \u092e\u093f\u0932\u094d\u0921\u0940\u0935",
        "Grape Powdery Mildew": "\u0905\u0902\u0917\u0942\u0930 \u0915\u093e \u091a\u0942\u0930\u094d\u0923\u0940 \u092e\u093f\u0932\u094d\u0921\u0940\u0935",
        "Mango Anthracnose": "\u0906\u092e \u0915\u093e \u090f\u0928\u094d\u0925\u094d\u0930\u0947\u0915\u094d\u0928\u094b\u0938",
        "Highly Optimal": "\u0905\u0924\u094d\u092f\u0902\u0924 \u0909\u092a\u092f\u0941\u0915\u094d\u0924",
        "Marginally Acceptable": "\u0938\u0940\u092e\u093e\u0902\u0924 \u0938\u094d\u0935\u0940\u0915\u093e\u0930\u094d\u092f",
        "Not Recommended": "\u0905\u0928\u0941\u0936\u0902\u0938\u093f\u0924 \u0928\u0939\u0940\u0902",
        "Secondary Possibility:": "\u0926\u094d\u0935\u093f\u0924\u0940\u092f\u0915 \u0938\u0902\u092d\u093e\u0935\u0928\u093e:",
        "Visual markers show slight overlapping characteristics with this secondary condition.": "\u0926\u0943\u0936\u094d\u092f \u0938\u0902\u0915\u0947\u0924\u0915 \u0907\u0938 \u0926\u094d\u0935\u093f\u0924\u0940\u092f\u0915 \u0938\u094d\u0925\u093f\u0924\u093f \u0915\u0947 \u0938\u093e\u0925 \u0939\u0932\u094d\u0915\u0940 \u0913\u0935\u0930\u0932\u0948\u092a\u093f\u0902\u0917 \u0935\u093f\u0936\u0947\u0937\u0924\u093e\u090f\u0902 \u0926\u0930\u094d\u0936\u093e\u0924\u0947 \u0939\u0948\u0902\u0964",
    },
    "kn": {
        "Note: Extremely low confidence disease detection. The uploaded image structure lies outside the trained dataset distribution. Please verify crop selection.": "ಗಮನಿಸಿ: ಅತ್ಯಂತ ಕಡಿಮೆ ವಿಶ್ವಾಸಾರ್ಹತೆಯ ರೋಗ ಪತ್ತೆಯಾಗಿದೆ. ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ಚಿತ್ರದ ರಚನೆಯು ತರಬೇತಿ ಪಡೆದ ಡೇಟಾಸೆಟ್‌ಗೆ ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ. ದಯವಿಟ್ಟು ಬೆಳೆ ಆಯ್ಕೆಯನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "Note: Moderate confidence disease detection. We recommend cross-referencing with local agricultural guides.": "ಗಮನಿಸಿ: ಮಧ್ಯಮ ವಿಶ್ವಾಸಾರ್ಹತೆಯ ರೋಗ ಪತ್ತೆಯಾಗಿದೆ. ಸ್ಥಳೀಯ ಕೃಷಿ ಮಾರ್ಗದರ್ಶಿಗಳನ್ನು ಪರಿಶೀಲಿಸಲು ನಾವು ಶಿಫಾರಸು ಮಾಡುತ್ತೇವೆ.",
        "Secondary Possibility:": "ದ್ವಿತೀಯ ಸಾಧ್ಯತೆ:",
        "Visual markers show slight overlapping characteristics with this secondary condition.": "ದೃಶ್ಯ ಗುಣಲಕ್ಷಣಗಳು ಈ ದ್ವಿತೀಯ ಸ್ಥಿತಿಯೊಂದಿಗೆ ಸಣ್ಣ ಹೊಂದಾಣಿಕೆಯನ್ನು ತೋರಿಸುತ್ತವೆ.",
        "Black Rot": "ಕಪ್ಪು ಕೊಳೆತ (ಬ್ಲಾಕ್ ರಾಟ್)",
        "Cedar Apple Rust": "ಸಿಡಾರ್ ಸೇಬು ತುಕ್ಕು ರೋಗ",
        "Apple Scab": "ಸೇಬು ಸ್ಕ್ಯಾಬ್ ರೋಗ",
        "Common Rust": "ಸಾಮಾನ್ಯ ತುಕ್ಕು ರೋಗ",
        "Northern Leaf Blight": "ಉತ್ತರ ಎಲೆ ರೋಗ (ಬ್ಲೈಟ್)",
        "Cercospora Leaf Spot": "ಸರ್ಕೋಸ್ಪೊರಾ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ",
        "Esca (Black Measles)": "ಎಸ್ಕಾ (ಕಪ್ಪು ದದ್ದು)",
        "Leaf Blight (Isariopsis Clavispora)": "ಎಲೆ ಬ್ಲೈಟ್ ರೋಗ",
        "Anthracnose": "ಆಂಥ್ರಾಕ್ನೋಸ್ ರೋಗ",
        "Bacterial Canker": "ಬ್ಯಾಕ್ಟೀರಿಯಲ್ ಕ್ಯಾಂಕರ್",
        "Die Back": "ಡೈ ಬ್ಯಾಕ್ (ಕೊಂಬೆ ಒಣಗುವ ರೋಗ)",
        "Powdery Mildew": "ಬೂದಿ ರೋಗ (ಪೌಡರಿ ಮಿಲ್ಡ್ಯೂ)",
        "Sooty Mould": "ಮಸಿ ರೋಗ (ಸೂಟಿ ಮೋಲ್ಡ್)",

        "Low": "\u0c95\u0ca1\u0cbf\u0cae\u0cc6",
        "Medium": "\u0cae\u0ca7\u0ccd\u0caf\u0cae",
        "High": "\u0c89\u0c9a\u0ccd\u0c9a",
        "Critical": "\u0c97\u0c82\u0cad\u0cc0\u0cb0",
        "Healthy": "\u0c86\u0cb0\u0cca\u0c97\u0ccd\u0caf\u0c95\u0cb0",
        "Apple": "\u0cb8\u0cc7\u0cac\u0cc1",
        "Corn": "\u0c9c\u0ccb\u0cb3\u0c9c\u0cc1\u0cb5\u0cbe\u0cb0\u0cbf",
        "Grape": "\u0ca6\u0ccd\u0cb0\u0cbe\u0c95\u0ccd\u0cb7\u0cbf",
        "Grapes": "\u0ca6\u0ccd\u0cb0\u0cbe\u0c95\u0ccd\u0cb7\u0cbf",
        "Mango": "\u0cae\u0cbe\u0cb5\u0cc1",
        "Apple Scab": "\u0cb8\u0cc7\u0cac\u0cc1 \u0c95\u0cc6\u0c9a\u0ccd\u0c9a\u0cc1 \u0cb0\u0ccb\u0c97",
        "Fire Blight": "\u0cac\u0cc6\u0c82\u0c95\u0cbf \u0cb0\u0ccb\u0c97",
        "Corn Common Rust": "\u0c9c\u0ccb\u0cb3\u0c9c\u0cc1\u0cb5\u0cbe\u0cb0\u0cbf \u0cb8\u0cbe\u0cae\u0cbe\u0ca8\u0ccd\u0caf \u0ca4\u0cc1\u0c95\u0ccd\u0c95\u0cc1 \u0cb0\u0ccb\u0c97",
        "Grape Downy Mildew": "\u0ca6\u0ccd\u0cb0\u0cbe\u0c95\u0ccd\u0cb7\u0cbf \u0c92\u0cc6\u0ca6\u0cc6 \u0cb0\u0ccb\u0c97",
        "Grape Powdery Mildew": "\u0ca6\u0ccd\u0cb0\u0cbe\u0c95\u0ccd\u0cb7\u0cbf \u0caa\u0cc1\u0ca1\u0cbf \u0c9a\u0cc1\u0c95\u0ccd\u0c95\u0cc6 \u0cb0\u0ccb\u0c97",
        "Mango Anthracnose": "\u0cae\u0cbe\u0cb5\u0cc1 \u0c95\u0cb2\u0cc6 \u0c9c\u0ccb\u0cb3 \u0cb0\u0ccb\u0c97",
        "Highly Optimal": "\u0c85\u0ca4\u0ccd\u0caf\u0c82\u0ca4 \u0cb8\u0cc2\u0c95\u0ccd\u0ca4",
        "Marginally Acceptable": "\u0cb8\u0cc0\u0cae\u0cbf\u0ca4 \u0cb8\u0ccd\u0cb5\u0cc0\u0c95\u0cbe\u0cb0\u0cbe\u0cb0\u0ccd\u0cb9",
        "Not Recommended": "\u0cb6\u0cbf\u0cab\u0cbe\u0cb0\u0cb8\u0cc1 \u0cae\u0cbe\u0ca1\u0cb2\u0cbe\u0c97\u0cbf\u0cb2\u0ccd\u0cb2",
        "Secondary Possibility:": "\u0ca6\u0ccd\u0cb5\u0cbf\u0ca4\u0cc0\u0caf \u0cb8\u0cbe\u0ca7\u0ccd\u0caf\u0ca4\u0cc6:",
        "Visual markers show slight overlapping characteristics with this secondary condition.": "\u0ca6\u0cc3\u0cb6\u0ccd\u0caf \u0c97\u0cc1\u0cb0\u0cc1\u0ca4\u0cc1\u0c97\u0cb3\u0cc1 \u0c88 \u0ca6\u0ccd\u0cb5\u0cbf\u0ca4\u0cc0\u0caf \u0cb8\u0ccd\u0ca5\u0cbf\u0ca4\u0cbf\u0caf\u0cca\u0c82\u0ca6\u0cbf\u0c97\u0cc6 \u0cb8\u0c82\u0c97 \u0c85\u0cb2\u0ccd\u0caa \u0c92\u0cb5\u0cb0\u0ccd\u0cb2\u0cbe\u0caa\u0cbf\u0c82\u0c97\u0ccd \u0cb2\u0c95\u0ccd\u0cb7\u0ca3\u0c97\u0cb3\u0ca8\u0ccd\u0ca8\u0cc1 \u0ca4\u0ccb\u0cb0\u0cbf\u0cb8\u0cc1\u0ca4\u0ccd\u0ca4\u0cb5\u0cc6.",
    },
}


def _gemini_translate(text: str, target_lang: str) -> str:
    """Uses Gemini API to perform robust language translation with model fallback."""
    try:
        import google.generativeai as genai
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            return None
        genai.configure(api_key=api_key)

        lang_names = {"hi": "Hindi", "kn": "Kannada", "en": "English"}
        target_lang_name = lang_names.get(target_lang.lower(), target_lang)
        prompt = (
            f"You are a professional agricultural translator. Translate the following text into {target_lang_name}. "
            f"Do NOT add any introductory or extra text, just return the exact translated text. "
            f"Keep the translation natural, clean, and easy for local farmers to understand.\n\nText: {text}"
        )

        pref_model = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")
        model_queue = [pref_model] + [m for m in GEMINI_MODELS if m != pref_model]

        for m_name in model_queue:
            try:
                model = genai.GenerativeModel(m_name)
                response = model.generate_content(prompt, request_options={"timeout": 20.0})
                res_text = response.text.strip()
                if res_text:
                    return res_text
            except Exception as me:
                log.warning(f"Translation with {m_name} failed: {me}. Trying next...")
                continue
        return None
    except Exception as e:
        log.warning(f"Gemini translate failed: {e}")
        return None


def _local_translate(text: str, target_lang: str) -> str:
    """Word-by-word local fallback using TRANSLATIONS dict."""
    local_dict = TRANSLATIONS.get(target_lang, {})
    # Try full phrase first
    if text in local_dict:
        return local_dict[text]
    # Word-by-word replacement for common terms
    result = text
    for eng, translated in sorted(local_dict.items(), key=lambda x: -len(x[0])):
        if eng in result:
            result = result.replace(eng, translated)
    return result


def translate_text(text: str, target_lang: str) -> str:
    """Translate full text with caching and fallback."""
    if not text or str(target_lang).lower() in ("en", "english"):
        return text

    target_lang = "kn" if str(target_lang).lower() in ("kn", "kannada") else ("hi" if str(target_lang).lower() in ("hi", "hindi") else "en")
    if target_lang == "en":
        return text

    # Check cache
    cache_key = f"{target_lang}::{text}"
    if cache_key in _TRANSLATION_CACHE:
        return _TRANSLATION_CACHE[cache_key]

    # Quick local dictionary match for short phrases
    local_dict = TRANSLATIONS.get(target_lang, {})
    if text in local_dict:
        return local_dict[text]

    # Try Gemini translation (primary, reliable)
    gemini_result = _gemini_translate(text, target_lang)
    if gemini_result:
        _TRANSLATION_CACHE[cache_key] = gemini_result
        return gemini_result

    # Fallback to local dictionary word replacement
    return _local_translate(text, target_lang)


def translate_batch(texts_dict: dict, target_lang: str) -> dict:
    """Translate multiple key-value text pairs in fast chunked Gemini calls."""
    if not texts_dict or str(target_lang).lower() in ("en", "english"):
        return texts_dict

    target_lang = "kn" if str(target_lang).lower() in ("kn", "kannada") else ("hi" if str(target_lang).lower() in ("hi", "hindi") else "en")
    if target_lang == "en":
        return texts_dict

    result = {}
    missing_to_translate = {}
    for k, v in texts_dict.items():
        if not v or not isinstance(v, str):
            result[k] = v
            continue
        cache_key = f"{target_lang}::{v}"
        if cache_key in _TRANSLATION_CACHE:
            result[k] = _TRANSLATION_CACHE[cache_key]
        else:
            local_dict = TRANSLATIONS.get(target_lang, {})
            if v in local_dict:
                result[k] = local_dict[v]
            else:
                missing_to_translate[k] = v

    if not missing_to_translate:
        return result

    # Chunk missing items into chunks of 4 for reliability
    items = list(missing_to_translate.items())
    chunks = [dict(items[i:i + 4]) for i in range(0, len(items), 4)]

    import google.generativeai as genai
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        genai.configure(api_key=api_key)
        lang_names = {"hi": "Hindi", "kn": "Kannada"}
        target_lang_name = lang_names.get(target_lang, target_lang)
        pref_model = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")
        model_queue = [pref_model] + [m for m in GEMINI_MODELS if m != pref_model]

        for chunk_idx, chunk in enumerate(chunks):
            if chunk_idx > 0:
                time.sleep(13)  # ~13s gap respects 5 RPM free tier (60s/5 = 12s per request)
            prompt = (
                f"Translate the values of each key in this JSON into {target_lang_name}. "
                f"Return ONLY a valid JSON object with the exact same keys and translated text:\n"
                + json.dumps(chunk, ensure_ascii=False)
            )
            translated_chunk = False
            for m_name in model_queue:
                try:
                    model = genai.GenerativeModel(m_name)
                    resp = model.generate_content(prompt, request_options={"timeout": 25.0})
                    resp_text = resp.text.strip()
                    if resp_text.startswith("```"):
                        lines_t = resp_text.splitlines()
                        resp_text = "\n".join(lines_t[1:-1] if lines_t[-1].startswith("```") else lines_t[1:])
                    parsed = json.loads(resp_text)
                    for k, tr in parsed.items():
                        if k in chunk and isinstance(tr, str):
                            result[k] = tr
                            _TRANSLATION_CACHE[f"{target_lang}::{chunk[k]}"] = tr
                    translated_chunk = True
                    break
                except Exception as me:
                    err_str = str(me)
                    if "429" in err_str:
                        log.warning(f"Batch translation chunk with {m_name} failed: {me}")
                        time.sleep(15)
                    else:
                        log.warning(f"Batch translation chunk with {m_name} failed: {me}")
                    continue

            if not translated_chunk:
                # Fall back to individual translation for each key in this chunk
                for k, v in chunk.items():
                    result[k] = translate_text(v, target_lang)

    else:
        for k, v in missing_to_translate.items():
            if k not in result:
                result[k] = _local_translate(v, target_lang)

    # Fill any remaining missing with local fallback
    for k, v in missing_to_translate.items():
        if k not in result:
            result[k] = _local_translate(v, target_lang)

    return result
