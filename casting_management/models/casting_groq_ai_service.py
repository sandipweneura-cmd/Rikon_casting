# -*- coding: utf-8 -*-
import json
import logging
import requests
from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-120b"
DECOMMISSIONED_MODELS = {
    'deepseek-r1-distill-llama-70b',
    'llama3-70b-8192',
    'llama3-8b-8192',
    'mixtral-8x7b-32768',
    'llama-3.2-11b-vision-preview',
    'llama-3.2-90b-vision-preview',
    'llama-3.1-8b-instant',
    'llama-3.3-70b-versatile',
}
CANDIDATE_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "groq/compound",
    "groq/compound-mini"
]

class CastingGroqAIService(models.AbstractModel):
    _name = "casting.groq.ai.service"
    _description = "Casting Groq AI Service Core"

    @api.model
    def _get_groq_api_key(self):
        api_key = self.env['ir.config_parameter'].sudo().get_param('casting_management.groq_api_key', default='')
        return (api_key or '').strip()

    @api.model
    def _get_groq_model(self):
        model_param = self.env['ir.config_parameter'].sudo().get_param('casting_management.groq_model', default='')
        model_param = (model_param or '').strip()
        if not model_param or model_param in DECOMMISSIONED_MODELS:
            self.env['ir.config_parameter'].sudo().set_param('casting_management.groq_model', DEFAULT_MODEL)
            return DEFAULT_MODEL
        return model_param

    @api.model
    def _call_groq_json(self, system_prompt, user_prompt, model=None):
        """
        Executes a Groq API request expecting a structured JSON response.
        """
        api_key = self._get_groq_api_key()
        if not api_key:
            raise UserError(_("Groq API Key is not configured! Please set it under Settings > Casting Management."))

        initial_model = model or self._get_groq_model()
        if initial_model in DECOMMISSIONED_MODELS:
            initial_model = DEFAULT_MODEL

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        # Model candidates list starting with chosen initial_model
        models_to_try = [initial_model] + [m for m in CANDIDATE_MODELS if m != initial_model]

        last_response = None
        for target_model in models_to_try:
            payload = {
                "model": target_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.0
            }
            try:
                response = requests.post(GROQ_ENDPOINT, headers=headers, json=payload, timeout=20)
                last_response = response
                if response.status_code == 200:
                    data = response.json()
                    choices = data.get("choices", [])
                    if not choices:
                        raise UserError(_("Groq AI returned an empty response."))
                    content_str = choices[0].get("message", {}).get("content", "{}")
                    # Update saved model to working model
                    self.env['ir.config_parameter'].sudo().set_param('casting_management.groq_model', target_model)
                    return json.loads(content_str)
                elif response.status_code == 404 and "model_not_found" in response.text:
                    _logger.warning("Groq Model %s not found (404), trying next candidate...", target_model)
                    continue
                else:
                    break
            except requests.exceptions.Timeout:
                raise UserError(_("Groq AI request timed out. Please check network connection."))
            except json.JSONDecodeError as e:
                _logger.error("Failed to parse Groq AI JSON output: %s", str(e))
                raise UserError(_("Failed to parse AI response. Please try again."))

        err_text = last_response.text if last_response else "Unknown error"
        status_code = last_response.status_code if last_response else 400
        _logger.error("Groq API Error (%s): %s", status_code, err_text)
        raise UserError(_("Groq AI Error (%s): %s") % (status_code, err_text))
