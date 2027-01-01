"""
AgroGuardian AI - Weather & Disease Spread Controller
"""
from flask import request
from utils.helpers import success_response, error_response
from utils.logger import get_logger
from services.weather_service import get_forecast, predict_future_risk
from services.translation_service import translate_text, translate_batch

log = get_logger("ctrl.weather")


def get_weather():
    """Handle GET /weather?days=7&city=Mysore,IN."""
    days = request.args.get("days", 7, type=int)
    days = min(max(days, 1), 10)  # Clamp 1-10
    city = request.args.get("city", "Mysore,IN")

    try:
        result = get_forecast(city, days)
        return success_response(result, f"{days}-day weather forecast for {city}")
    except Exception as e:
        log.error(f"Weather forecast error: {e}")
        return error_response(f"Forecast failed: {str(e)}", 500)


def predict_future_risk_handler():
    """Handle POST /predict/weather-engine with optional language translation."""
    data = request.get_json() or {}
    crop = data.get("crop", "Corn")
    location = data.get("location", "Mysore")
    date_str = data.get("date", "2026-06-05")
    time_str = data.get("time", "16:00")
    language = data.get("language", "en")

    try:
        result = predict_future_risk(crop, location, date_str, time_str)

        # Translate results if language is not English
        if language in ("kn", "hi"):
            result = _translate_result(result, language)

        return success_response(result, f"Disease spread prediction for {crop} in {location}")
    except Exception as e:
        log.error(f"Weather engine error: {e}")
        return error_response(f"Prediction engine failed: {str(e)}", 500)


def _translate_result(result, language):
    """Translate disease names, causes, cures, and explanations using fast batch translation."""
    try:
        texts_to_translate = {}
        for idx, disease in enumerate(result.get("diseases", [])):
            if disease.get("disease_name"):
                texts_to_translate[f"dis_{idx}"] = disease["disease_name"]
            if disease.get("farmer_explanation"):
                texts_to_translate[f"exp_{idx}"] = disease["farmer_explanation"]
            if disease.get("why_explanation"):
                texts_to_translate[f"why_{idx}"] = disease["why_explanation"]
            if disease.get("risk_level"):
                texts_to_translate[f"risk_{idx}"] = disease["risk_level"]

            actions = disease.get("recommended_actions", {})
            for key in ["immediate_action", "preventive_action", "chemical_control", "biological_control", "irrigation_control"]:
                if actions.get(key):
                    texts_to_translate[f"act_{idx}_{key}"] = actions[key]

            for f_idx, factor in enumerate(disease.get("cause_factors", [])):
                if factor.get("factor"):
                    texts_to_translate[f"fac_{idx}_{f_idx}_f"] = factor["factor"]
                if factor.get("impact"):
                    texts_to_translate[f"fac_{idx}_{f_idx}_i"] = factor["impact"]

            remedies = disease.get("remedies", {})
            if remedies:
                for p_idx, p in enumerate(remedies.get("prevention", [])):
                    if p:
                        texts_to_translate[f"rem_p_{idx}_{p_idx}"] = p
                for c_idx, c in enumerate(remedies.get("cure", [])):
                    if c:
                        texts_to_translate[f"rem_c_{idx}_{c_idx}"] = c

        if texts_to_translate:
            trans = translate_batch(texts_to_translate, language)
            for idx, disease in enumerate(result.get("diseases", [])):
                if f"dis_{idx}" in trans:
                    disease["disease_name"] = trans[f"dis_{idx}"]
                if f"exp_{idx}" in trans:
                    disease["farmer_explanation"] = trans[f"exp_{idx}"]
                if f"why_{idx}" in trans:
                    disease["why_explanation"] = trans[f"why_{idx}"]
                if f"risk_{idx}" in trans:
                    disease["risk_level"] = trans[f"risk_{idx}"]

                actions = disease.get("recommended_actions", {})
                for key in ["immediate_action", "preventive_action", "chemical_control", "biological_control", "irrigation_control"]:
                    if f"act_{idx}_{key}" in trans:
                        actions[key] = trans[f"act_{idx}_{key}"]

                for f_idx, factor in enumerate(disease.get("cause_factors", [])):
                    if f"fac_{idx}_{f_idx}_f" in trans:
                        factor["factor"] = trans[f"fac_{idx}_{f_idx}_f"]
                    if f"fac_{idx}_{f_idx}_i" in trans:
                        factor["impact"] = trans[f"fac_{idx}_{f_idx}_i"]

                remedies = disease.get("remedies", {})
                if remedies:
                    if remedies.get("prevention"):
                        remedies["prevention"] = [trans.get(f"rem_p_{idx}_{p_idx}", p) for p_idx, p in enumerate(remedies["prevention"])]
                    if remedies.get("cure"):
                        remedies["cure"] = [trans.get(f"rem_c_{idx}_{c_idx}", c) for c_idx, c in enumerate(remedies["cure"])]

    except Exception as e:
        log.warning(f"Translation error (non-fatal): {e}")

    return result
