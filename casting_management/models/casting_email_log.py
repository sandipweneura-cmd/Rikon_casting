# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingEmailLog(models.Model):
    _name = 'casting.email.log'
    _description = 'Email Log'
    _auto = False
    _order = 'date desc, id desc'

    email_state = fields.Selection(
        selection=[
            ('outgoing', 'Outgoing'),
            ('sent', 'Sent'),
            ('received', 'Received'),
            ('exception', 'Exception'),
            ('cancel', 'Cancelled'),
        ],
        string='Email Sent Status',
        readonly=True,
    )
    party_name = fields.Char(string='Party Name', readonly=True)
    customer_order_no = fields.Char(string='Customer Order No.', readonly=True)
    date = fields.Datetime(string='Date', readonly=True)
    subject = fields.Char(string='Subject', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_email_log;
            CREATE OR REPLACE VIEW casting_email_log AS (
                SELECT
                    mm.id                                                   AS id,
                    mm.state                                                AS email_state,
                    COALESCE(rp.name, mm.email_to)                         AS party_name,
                    CASE
                        WHEN msg.model = 'sale.order' AND msg.res_id IS NOT NULL
                        THEN (
                            SELECT so.client_order_ref
                            FROM sale_order so
                            WHERE so.id = msg.res_id
                        )
                        ELSE NULL
                    END                                                     AS customer_order_no,
                    COALESCE(msg.date, msg.create_date)                     AS date,
                    msg.subject                                             AS subject
                FROM mail_mail mm
                LEFT JOIN mail_message msg ON msg.id = mm.mail_message_id
                LEFT JOIN res_partner rp
                    ON rp.id = (
                        SELECT mmp.res_partner_id
                        FROM mail_mail_res_partner_rel mmp
                        WHERE mmp.mail_mail_id = mm.id
                        LIMIT 1
                    )
            );
        """)
