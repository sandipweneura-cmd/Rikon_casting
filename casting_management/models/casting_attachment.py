# -*- coding: utf-8 -*-
from odoo import models

class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    def action_preview_attachment(self):
        self.ensure_one()
        if self.mimetype and self.mimetype.startswith('image/'):
            url = f'/web/image/{self.id}'
        else:
            url = f'/web/content/{self.id}?download=0'
        return {
            'type': 'ir.actions.act_url',
            'url': url,
            'target': 'new',
        }
