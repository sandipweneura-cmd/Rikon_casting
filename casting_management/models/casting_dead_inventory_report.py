# -*- coding: utf-8 -*-
from odoo import api, fields, models
from datetime import datetime, timedelta

class CastingDeadInventoryReport(models.AbstractModel):
    _name = 'casting.dead.inventory.report'
    _description = 'Dead Inventory Report'

    @api.model
    def get_dead_inventory_data(self, days):
        """
        Returns products that have not been consumed/shipped for more than `days` days,
        but still have stock > 0.
        """
        threshold_date = datetime.now() - timedelta(days=days)

        # 1. Fetch all products with stock > 0
        products = self.env['product.product'].search([('qty_available', '>', 0)])
        
        # 2. Get last outward move/consumption dates using SQL for performance
        self.env.cr.execute("""
            SELECT 
                product_id,
                MAX(last_date) AS last_date
            FROM (
                -- Source 1: Stock Moves
                SELECT 
                    sm.product_id,
                    sm.date AS last_date
                FROM stock_move sm
                JOIN stock_location sl_src ON sm.location_id = sl_src.id
                JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
                WHERE sm.state = 'done'
                  AND sl_src.usage = 'internal'
                  AND sl_dest.usage != 'internal'
                
                UNION ALL
                
                -- Source 2: Core Production Sand Consumption
                SELECT
                    pp.id AS product_id,
                    cp.date::timestamp AS last_date
                FROM casting_core_production cp
                JOIN casting_sand_type_line pt_line ON cp.sand_type_id = pt_line.sand_type_id
                JOIN product_product pp ON pp.product_tmpl_id = pt_line.material_id
                WHERE cp.is_applied = True
                
                UNION ALL
                
                -- Source 3: Molding Production Sand Consumption
                SELECT
                    pp.id AS product_id,
                    mp.date::timestamp AS last_date
                FROM casting_molding_production mp
                JOIN casting_sand_type_line pt_line ON mp.sand_type_id = pt_line.sand_type_id
                JOIN product_product pp ON pp.product_tmpl_id = pt_line.material_id
                WHERE mp.state = 'registered'
                
                UNION ALL
                
                -- Source 4: Melting Production Raw Material Consumption
                SELECT
                    pp.id AS product_id,
                    cme.date::timestamp AS last_date
                FROM casting_melting_consumption_line cmcl
                JOIN casting_melting_entry cme ON cmcl.melting_id = cme.id
                JOIN product_product pp ON pp.product_tmpl_id = cmcl.raw_material_id
                WHERE cme.is_applied = True
            ) sub
            GROUP BY product_id
        """)
        last_move_map = {r['product_id']: r['last_date'] for r in self.env.cr.dictfetchall()}

        rows = []
        for p in products:
            # Check last date or fallback to creation date
            last_date = last_move_map.get(p.id) or p.create_date or datetime.now()
            
            # Normalize to datetime object
            if isinstance(last_date, str):
                try:
                    last_date = datetime.strptime(last_date[:19], '%Y-%m-%d %H:%M:%S')
                except Exception:
                    last_date = datetime.now()
            elif isinstance(last_date, datetime):
                pass
            else:
                last_date = datetime.combine(last_date, datetime.min.time())

            # Filter out active items
            if last_date <= threshold_date:
                # Categories mapping to Group and Sub Group
                categ = p.categ_id
                sub_group = categ.name or ''
                group = categ.parent_id.name or ''
                if not group:
                    group = sub_group
                    sub_group = ''

                rows.append({
                    'item_code': p.default_code or '',
                    'item_name': p.name or '',
                    'group_name': group,
                    'sub_group_name': sub_group,
                    'stock': p.qty_available or 0.0,
                    'last_date': last_date.strftime('%Y-%m-%d'),
                })

        # Sort by code
        rows = sorted(rows, key=lambda x: (x['item_code'], x['item_name']))
        for idx, r in enumerate(rows):
            r['sr_no'] = idx + 1

        return rows
