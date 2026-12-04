# -*- coding: utf-8 -*-
from odoo import fields, models, _


class CastingReminderLog(models.Model):
    _name = 'casting.reminder.log'
    _description = 'Reminder Log'
    _auto = False
    _order = 'reminder_time desc, id desc'

    reminder_title = fields.Char(string='Reminder Title', readonly=True)
    user_from = fields.Char(string='User From', readonly=True)
    user_to = fields.Char(string='User To', readonly=True)
    reminder_time = fields.Datetime(string='Reminder Time', readonly=True)
    is_read = fields.Boolean(string='Read', readonly=True)
    read_datetime = fields.Datetime(string='Read DateTime', readonly=True)
    read_difference = fields.Char(string='Read Difference (In Hr:Mn)', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_reminder_log;
            CREATE OR REPLACE VIEW casting_reminder_log AS (
                SELECT
                    mn.id                                                               AS id,
                    COALESCE(mm.subject,
                        LEFT(REGEXP_REPLACE(mm.body, '<[^>]*>', '', 'g'), 80)
                    )                                                                   AS reminder_title,
                    rp_from.name                                                        AS user_from,
                    rp_to.name                                                          AS user_to,
                    mm.date                                                             AS reminder_time,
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
                JOIN res_partner rp_to ON rp_to.id = mn.res_partner_id
                LEFT JOIN res_partner rp_from ON rp_from.id = mm.author_id
                WHERE mn.notification_type = 'inbox'
                  AND mm.message_type = 'auto_comment'
            );
        """)
