# -*- coding: utf-8 -*-
from odoo import fields, models, _
from odoo.exceptions import UserError

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    groq_api_key = fields.Char(
        string='Groq API Key',
        config_parameter='casting_management.groq_api_key',
        help="API Key for Groq's LLM to power AI Predictive Rejection Risk Guard"
    )

    groq_model = fields.Char(
        string='Groq AI Model',
        default='llama-3.3-70b-versatile',
        config_parameter='casting_management.groq_model',
        help="Model ID from Groq Console (e.g. llama-3.3-70b-versatile, openai/gpt-oss-120b, deepseek-r1-distill-qwen-32b)"
    )

    def action_test_groq_connection(self):
        self.ensure_one()
        ai_service = self.env['casting.groq.ai.service']
        res = ai_service._call_groq_json(
            system_prompt="You are a helpful assistant. Respond with JSON: {\"status\": \"ok\", \"message\": \"Groq connection successful!\"}",
            user_prompt="Test connection"
        )
        msg = res.get("message", "Groq AI Connected Successfully!")
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Groq AI Status'),
                'message': msg,
                'type': 'success',
                'sticky': False,
            }
        }
