# -*- coding: utf-8 -*-
import json

def migrate(cr, version):
    if not version:
        return

    # Check if legacy tables exist. If not, do nothing.
    cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_chill')")
    has_chill = cr.fetchone()[0]
    cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_sand_type')")
    has_sand = cr.fetchone()[0]
    cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_core')")
    has_core = cr.fetchone()[0]
    cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_pattern')")
    has_pattern = cr.fetchone()[0]

    if not (has_chill or has_sand or has_core or has_pattern):
        return

    # Get defaults for product template creation
    cr.execute("SELECT id FROM uom_uom ORDER BY id LIMIT 1")
    uom_id = cr.fetchone()[0]
    cr.execute("SELECT id FROM product_category ORDER BY id LIMIT 1")
    categ_id = cr.fetchone()[0]

    chill_map = {}
    sand_map = {}
    core_map = {}
    pattern_map = {}

    # 1. Migrate Chills
    if has_chill:
        cr.execute("SELECT id, code, name FROM casting_chill")
        chills = cr.fetchall()
        for chill_id_old, code, name in chills:
            cr.execute("SELECT id FROM product_template WHERE default_code = %s", (code,))
            res = cr.fetchone()
            if res:
                chill_map[chill_id_old] = res[0]
            else:
                name_json = json.dumps({'en_US': name})
                cr.execute("""
                    INSERT INTO product_template (name, type, active, sale_ok, purchase_ok, uom_id, tracking, service_tracking, categ_id, default_code, create_date, write_date)
                    VALUES (%s, 'product', true, false, true, %s, 'none', 'no', %s, %s, now(), now())
                    RETURNING id
                """, (name_json, uom_id, categ_id, code))
                tmpl_id = cr.fetchone()[0]
                cr.execute("""
                    INSERT INTO product_product (product_tmpl_id, active, combination_indices, create_date, write_date)
                    VALUES (%s, true, '', now(), now())
                """, (tmpl_id,))
                chill_map[chill_id_old] = tmpl_id

    # 2. Migrate Sands
    if has_sand:
        cr.execute("SELECT id, name FROM casting_sand_type")
        sands = cr.fetchall()
        for sand_id_old, name in sands:
            cr.execute("SELECT id FROM product_template WHERE name->>'en_US' = %s", (name,))
            res = cr.fetchone()
            if res:
                sand_map[sand_id_old] = res[0]
            else:
                name_json = json.dumps({'en_US': name})
                cr.execute("""
                    INSERT INTO product_template (name, type, active, sale_ok, purchase_ok, uom_id, tracking, service_tracking, categ_id, create_date, write_date)
                    VALUES (%s, 'product', true, false, true, %s, 'none', 'no', %s, now(), now())
                    RETURNING id
                """, (name_json, uom_id, categ_id))
                tmpl_id = cr.fetchone()[0]
                cr.execute("""
                    INSERT INTO product_product (product_tmpl_id, active, combination_indices, create_date, write_date)
                    VALUES (%s, true, '', now(), now())
                """, (tmpl_id,))
                sand_map[sand_id_old] = tmpl_id

    # 3. Migrate Patterns
    if has_pattern:
        cr.execute("SELECT id, name FROM casting_pattern")
        patterns = cr.fetchall()
        for pat_id_old, name in patterns:
            cr.execute("SELECT id FROM product_template WHERE default_code = %s", (name,))
            res = cr.fetchone()
            if res:
                pattern_map[pat_id_old] = res[0]
            else:
                name_json = json.dumps({'en_US': name})
                cr.execute("""
                    INSERT INTO product_template (name, type, active, sale_ok, purchase_ok, uom_id, tracking, service_tracking, categ_id, default_code, create_date, write_date)
                    VALUES (%s, 'consu', true, false, true, %s, 'none', 'no', %s, %s, now(), now())
                    RETURNING id
                """, (name_json, uom_id, categ_id, name))
                tmpl_id = cr.fetchone()[0]
                cr.execute("""
                    INSERT INTO product_product (product_tmpl_id, active, combination_indices, create_date, write_date)
                    VALUES (%s, true, '', now(), now())
                """, (tmpl_id,))
                pattern_map[pat_id_old] = tmpl_id

    # 4. Migrate Cores
    if has_core:
        cr.execute("SELECT id, name FROM casting_core")
        cores = cr.fetchall()
        for core_id_old, name in cores:
            cr.execute("SELECT id FROM product_template WHERE name->>'en_US' = %s", (name,))
            res = cr.fetchone()
            if res:
                core_map[core_id_old] = res[0]
            else:
                name_json = json.dumps({'en_US': name})
                cr.execute("""
                    INSERT INTO product_template (name, type, active, sale_ok, purchase_ok, uom_id, tracking, service_tracking, categ_id, create_date, write_date)
                    VALUES (%s, 'product', true, false, true, %s, 'none', 'no', %s, now(), now())
                    RETURNING id
                """, (name_json, uom_id, categ_id))
                tmpl_id = cr.fetchone()[0]
                cr.execute("""
                    INSERT INTO product_product (product_tmpl_id, active, combination_indices, create_date, write_date)
                    VALUES (%s, true, '', now(), now())
                """, (tmpl_id,))
                core_map[core_id_old] = tmpl_id

    # Drop legacy foreign key constraints to prevent Postgres violations when updating foreign key columns
    cr.execute("ALTER TABLE IF EXISTS pattern_chill_line DROP CONSTRAINT IF EXISTS pattern_chill_line_chill_id_fkey")
    cr.execute("ALTER TABLE IF EXISTS pattern_chill_line DROP CONSTRAINT IF EXISTS pattern_chill_line_pattern_id_fkey")
    
    tables_patterns = ['pattern_sprue_line', 'pattern_runner_line', 'pattern_ingate_line', 'pattern_riser_line', 'pattern_consumable_line']
    for t in tables_patterns:
        cr.execute(f"ALTER TABLE IF EXISTS {t} DROP CONSTRAINT IF EXISTS {t}_pattern_id_fkey")
        
    cr.execute("ALTER TABLE IF EXISTS casting_core_line DROP CONSTRAINT IF EXISTS casting_core_line_core_id_fkey")
    cr.execute("ALTER TABLE IF EXISTS casting_sand_type_line DROP CONSTRAINT IF EXISTS casting_sand_type_line_sand_type_id_fkey")
    cr.execute("ALTER TABLE IF EXISTS casting_mold_line_casting_sand_type_rel DROP CONSTRAINT IF EXISTS casting_mold_line_casting_sand_type_r_casting_sand_type_id_fkey")

    # 5. Update foreign keys in child tables
    # Chills Line
    cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'pattern_chill_line')")
    if cr.fetchone()[0]:
        for old_chill, new_chill in chill_map.items():
            cr.execute("UPDATE pattern_chill_line SET chill_id = %s WHERE chill_id = %s", (new_chill, old_chill))
        for old_pat, new_pat in pattern_map.items():
            cr.execute("UPDATE pattern_chill_line SET pattern_id = %s WHERE pattern_id = %s", (new_pat, old_pat))

    # Pattern Sprue/Runner/InGate/Riser/Consumables Lines
    tables = ['pattern_sprue_line', 'pattern_runner_line', 'pattern_ingate_line', 'pattern_riser_line', 'pattern_consumable_line']
    for t in tables:
        cr.execute(f"SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = '{t}')")
        if cr.fetchone()[0]:
            for old_pat, new_pat in pattern_map.items():
                cr.execute(f"UPDATE {t} SET pattern_id = %s WHERE pattern_id = %s", (new_pat, old_pat))

    # Core Detail Lines
    cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_core_line')")
    if cr.fetchone()[0]:
        for old_core, new_core in core_map.items():
            cr.execute("UPDATE casting_core_line SET core_id = %s WHERE core_id = %s", (new_core, old_core))

    # Sand Type Lines
    cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_sand_type_line')")
    if cr.fetchone()[0]:
        for old_sand, new_sand in sand_map.items():
            cr.execute("UPDATE casting_sand_type_line SET sand_type_id = %s WHERE sand_type_id = %s", (new_sand, old_sand))

    # Mold Line Sand type rel
    cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'casting_mold_line_casting_sand_type_rel')")
    if cr.fetchone()[0]:
        for old_sand, new_sand in sand_map.items():
            cr.execute("UPDATE casting_mold_line_casting_sand_type_rel SET casting_sand_type_id = %s WHERE casting_sand_type_id = %s", (new_sand, old_sand))
