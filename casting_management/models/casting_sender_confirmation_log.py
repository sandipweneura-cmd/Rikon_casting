# -*- coding: utf-8 -*-
from odoo import fields, models, _


class CastingSenderConfirmationLog(models.Model):
    _name = 'casting.sender.confirmation.log'
    _description = 'Sender Confirmation Log'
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
            DROP VIEW IF EXISTS casting_sender_confirmation_log;
            CREATE OR REPLACE VIEW casting_sender_confirmation_log AS (
                SELECT
                    mm.id                                                               AS id,
                    msg.subject                                                         AS reminder_title,
                    rp_from.name                                                        AS user_from,
                    COALESCE(rp_to.name, mm.email_to)                                  AS user_to,
                    msg.create_date                                                     AS reminder_time,
                    (mm.state = 'sent')                                                AS is_read,
                    CASE
                        WHEN mm.state = 'sent' THEN msg.date
                        ELSE NULL
                    END                                                                 AS read_datetime,
                    CASE
                        WHEN mm.state = 'sent'
                          AND msg.date IS NOT NULL
                          AND msg.create_date IS NOT NULL THEN
                            LPAD(
                                EXTRACT(HOUR FROM (msg.date - msg.create_date))::TEXT,
                                2, '0'
                            ) || ':' ||
                            LPAD(
                                (EXTRACT(MINUTE FROM (msg.date - msg.create_date))::INTEGER % 60)::TEXT,
                                2, '0'
                            )
                        ELSE NULL
                    END                                                                 AS read_difference
                FROM mail_mail mm
                JOIN mail_message msg ON msg.id = mm.mail_message_id
                LEFT JOIN res_partner rp_from ON rp_from.id = msg.author_id
                LEFT JOIN res_partner rp_to ON rp_to.id = (
                    SELECT mmp.res_partner_id
                    FROM mail_mail_res_partner_rel mmp
                    WHERE mmp.mail_mail_id = mm.id
                    LIMIT 1
                )
                WHERE mm.state = 'sent'
            );
        """)
