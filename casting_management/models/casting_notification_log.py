# -*- coding: utf-8 -*-
from odoo import fields, models, _


class CastingNotificationLog(models.Model):
    _name = 'casting.notification.log'
    _description = 'Notification Log'
    _auto = False
    _order = 'notification_time desc, id desc'

    notification_title = fields.Char(string='Notification Title', readonly=True)
    body = fields.Html(string='Body', readonly=True)
    user_name = fields.Char(string='User', readonly=True)
    notification_time = fields.Datetime(string='Notification Time', readonly=True)
    is_read = fields.Boolean(string='Read', readonly=True)
    read_datetime = fields.Datetime(string='Read DateTime', readonly=True)
    read_difference = fields.Char(string='Read Difference (In Hr:Mn)', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_notification_log;
            CREATE OR REPLACE VIEW casting_notification_log AS (
                SELECT
                    mn.id                                                               AS id,
                    COALESCE(mm.subject, LEFT(REGEXP_REPLACE(mm.body, '<[^>]*>', '', 'g'), 80))
                                                                                        AS notification_title,
                    mm.body                                                             AS body,
                    rp.name                                                             AS user_name,
                    mm.date                                                             AS notification_time,
                    mn.is_read                                                          AS is_read,
                    mn.read_date                                                        AS read_datetime,
                    CASE
                        WHEN mn.is_read AND mn.read_date IS NOT NULL AND mm.date IS NOT NULL THEN
                            LPAD(
                                EXTRACT(HOUR FROM (mn.read_date - mm.date))::TEXT,
                                2, '0'
                            ) || ':' ||
                            LPAD(
                                (EXTRACT(MINUTE FROM (mn.read_date - mm.date))::INTEGER % 60)::TEXT,
                                2, '0'
                            )
                        ELSE NULL
                    END                                                                 AS read_difference
                FROM mail_notification mn
                JOIN mail_message mm ON mm.id = mn.mail_message_id
                JOIN res_partner rp ON rp.id = mn.res_partner_id
                WHERE mn.notification_type = 'inbox'
            );
        """)

    def action_show_body(self):
        """Open a popup to display the notification body content."""
        return {
            'name': _('Notification Detail'),
            'type': 'ir.actions.act_window',
            'res_model': 'casting.notification.log',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': self.env.ref(
                'casting_management.view_casting_notification_log_form'
            ).id,
            'target': 'new',
        }
