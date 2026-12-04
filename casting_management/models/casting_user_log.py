# -*- coding: utf-8 -*-
from odoo import fields, models


class CastingUserLogSummary(models.Model):
    _name = 'casting.user.log.summary'
    _description = 'User Log Summary'
    _auto = False
    _order = 'log_date desc'

    log_date = fields.Date(string='Date', readonly=True)
    max_login = fields.Integer(string='Max Login', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_user_log_summary;
            CREATE OR REPLACE VIEW casting_user_log_summary AS (
                SELECT
                    ROW_NUMBER() OVER (ORDER BY CAST(rdl.first_activity AS DATE) DESC) AS id,
                    CAST(rdl.first_activity AS DATE)                                    AS log_date,
                    COUNT(DISTINCT rdl.user_id)                                         AS max_login
                FROM res_device_log rdl
                WHERE rdl.revoked IS NOT TRUE
                  AND rdl.first_activity IS NOT NULL
                GROUP BY CAST(rdl.first_activity AS DATE)
            );
        """)


class CastingUserLogDetail(models.Model):
    _name = 'casting.user.log.detail'
    _description = 'User Log Detail'
    _auto = False
    _order = 'login_date desc'

    user_name = fields.Char(string='User Name', readonly=True)
    login_date = fields.Datetime(string='Login Date', readonly=True)
    logout_date = fields.Datetime(string='Logout Date', readonly=True)
    duration = fields.Char(string='Duration', readonly=True)
    ip_address = fields.Char(string='IP Address', readonly=True)
    machine_name = fields.Char(string='Machine Name', readonly=True)

    def init(self):
        self.env.cr.execute("""
            DROP VIEW IF EXISTS casting_user_log_detail;
            CREATE OR REPLACE VIEW casting_user_log_detail AS (
                SELECT
                    rdl.id                                                          AS id,
                    rp.name                                                         AS user_name,
                    rdl.first_activity                                              AS login_date,
                    rdl.last_activity                                               AS logout_date,
                    CASE
                        WHEN rdl.last_activity IS NOT NULL AND rdl.first_activity IS NOT NULL THEN
                            LPAD(
                                EXTRACT(HOUR FROM (rdl.last_activity - rdl.first_activity))::TEXT,
                                2, '0'
                            ) || ':' ||
                            LPAD(
                                (EXTRACT(MINUTE FROM (rdl.last_activity - rdl.first_activity))::INTEGER % 60)::TEXT,
                                2, '0'
                            )
                        ELSE NULL
                    END                                                             AS duration,
                    rdl.ip_address                                                  AS ip_address,
                    INITCAP(COALESCE(rdl.platform, '') || ' ' || COALESCE(rdl.browser, ''))
                                                                                    AS machine_name
                FROM res_device_log rdl
                JOIN res_users ru ON ru.id = rdl.user_id
                JOIN res_partner rp ON rp.id = ru.partner_id
                WHERE rdl.revoked IS NOT TRUE
            );
        """)
