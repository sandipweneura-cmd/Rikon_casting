# -*- coding: utf-8 -*-
"""
Migration: 19.0.1.0.2 -> 19.0.1.0.3
Convert `gread` on `product_template` from float (double precision) to varchar
so users can enter GFN ranges (e.g. "65-52"), clearing old 0.0 defaults.
"""


def migrate(cr, version):
    if not version:
        return
    cr.execute("""
        SELECT data_type
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'product_template'
          AND column_name = 'gread'
    """)
    row = cr.fetchone()
    if row and row[0] in ('double precision', 'real', 'numeric', 'integer', 'bigint'):
        cr.execute("""
            ALTER TABLE product_template
            ALTER COLUMN gread TYPE varchar
            USING CASE
                WHEN gread IS NULL OR gread = 0 THEN NULL
                ELSE gread::varchar
            END
        """)

