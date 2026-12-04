# -*- coding: utf-8 -*-
from odoo import api, fields, models

class CastingOpdReport(models.AbstractModel):
    _name = 'casting.opd.report'
    _description = 'OPD Report'

    @api.model
    def get_opd_data(self, year):
        """
        Returns statistics for the OPD report for a given year.
        Calculations are grouped by product (casting).
        """
        cr = self.env.cr

        # 1. Fetch all product templates that are castings
        # We need their id, name, default_code, weight, and current stock (qty_available)
        products = self.env['product.template'].search([('casting_ok', '=', True)])
        product_map = {}
        for p in products:
            product_map[p.id] = {
                'id': p.id,
                'name': p.name or '',
                'code': p.default_code or '',
                'weight': p.spec_after_fettling_weight or 0.0,
                'stock': p.qty_available or 0.0,
                'order_qty': 0.0,
                'order_val': 0.0,
                'prod_qty': 0.0,
                'rej_qty': 0.0,
                'disp_qty': 0.0,
                'disp_amt': 0.0,
            }

        if not product_map:
            return []

        # 2. Query Sale Order Lines for Order Qty and Order Value in the selected year
        cr.execute("""
            SELECT 
                pp.product_tmpl_id AS casting_id,
                SUM(COALESCE(sol.product_uom_qty, 0.0)) AS order_qty,
                SUM(COALESCE(sol.price_subtotal, 0.0)) AS order_val
            FROM sale_order_line sol
            JOIN sale_order so ON sol.order_id = so.id
            JOIN product_product pp ON sol.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            WHERE so.state IN ('sale', 'done')
              AND pt.casting_ok = true
              AND EXTRACT(YEAR FROM so.date_order)::INT = %(year)s
            GROUP BY pp.product_tmpl_id
        """, {'year': year})
        for r in cr.dictfetchall():
            cid = r['casting_id']
            if cid in product_map:
                product_map[cid]['order_qty'] = float(r['order_qty'] or 0)
                product_map[cid]['order_val'] = float(r['order_val'] or 0)

        # 3. Query Stock Moves for Production, Rejection, and Dispatches in the selected year
        # Production Qty: src_usage = 'production' and dest_usage = 'internal'
        cr.execute("""
            SELECT 
                pp.product_tmpl_id AS casting_id,
                SUM(COALESCE(sm.quantity, 0.0)) AS prod_qty
            FROM stock_move sm
            JOIN product_product pp ON sm.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            JOIN stock_location sl_src ON sm.location_id = sl_src.id
            JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
            WHERE sm.state = 'done'
              AND pt.casting_ok = true
              AND sl_src.usage = 'production'
              AND sl_dest.usage = 'internal'
              AND EXTRACT(YEAR FROM sm.date)::INT = %(year)s
            GROUP BY pp.product_tmpl_id
        """, {'year': year})
        for r in cr.dictfetchall():
            cid = r['casting_id']
            if cid in product_map:
                product_map[cid]['prod_qty'] = float(r['prod_qty'] or 0)

        # Rejection Qty: src_usage = 'internal' and scrap_id is not null
        cr.execute("""
            SELECT 
                pp.product_tmpl_id AS casting_id,
                SUM(COALESCE(sm.quantity, 0.0)) AS rej_qty
            FROM stock_move sm
            JOIN product_product pp ON sm.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            JOIN stock_location sl_src ON sm.location_id = sl_src.id
            WHERE sm.state = 'done'
              AND pt.casting_ok = true
              AND sl_src.usage = 'internal'
              AND sm.scrap_id IS NOT NULL
              AND EXTRACT(YEAR FROM sm.date)::INT = %(year)s
            GROUP BY pp.product_tmpl_id
        """, {'year': year})
        for r in cr.dictfetchall():
            cid = r['casting_id']
            if cid in product_map:
                product_map[cid]['rej_qty'] = float(r['rej_qty'] or 0)

        # Dispatch Qty and Dispatch Amt: src_usage = 'internal' and dest_usage = 'customer'
        cr.execute("""
            SELECT 
                pp.product_tmpl_id AS casting_id,
                SUM(COALESCE(sm.quantity, 0.0)) AS disp_qty,
                SUM(COALESCE(sm.quantity, 0.0) * COALESCE(sol.price_unit, 0.0)) AS disp_amt
            FROM stock_move sm
            JOIN product_product pp ON sm.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            JOIN stock_location sl_src ON sm.location_id = sl_src.id
            JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
            LEFT JOIN sale_order_line sol ON sm.sale_line_id = sol.id
            WHERE sm.state = 'done'
              AND pt.casting_ok = true
              AND sl_src.usage = 'internal'
              AND sl_dest.usage = 'customer'
              AND EXTRACT(YEAR FROM sm.date)::INT = %(year)s
            GROUP BY pp.product_tmpl_id
        """, {'year': year})
        for r in cr.dictfetchall():
            cid = r['casting_id']
            if cid in product_map:
                product_map[cid]['disp_qty'] = float(r['disp_qty'] or 0)
                product_map[cid]['disp_amt'] = float(r['disp_amt'] or 0)

        # 4. Construct final list of rows, calculate weights, pending values, and complete percentage
        rows = []
        sr_no = 1
        # Sort by product code or name
        sorted_keys = sorted(product_map.keys(), key=lambda k: (product_map[k]['code'], product_map[k]['name']))
        for cid in sorted_keys:
            p = product_map[cid]
            wt = p['weight']

            order_qty = p['order_qty']
            disp_qty = p['disp_qty']
            
            pend_qty = max(0.0, order_qty - disp_qty)
            order_complete = 0.0
            if order_qty > 0.0:
                order_complete = min(100.0, (disp_qty / order_qty) * 100.0)
            elif disp_qty > 0.0:
                order_complete = 100.0

            rows.append({
                'id': p['id'],
                'sr_no': sr_no,
                'name': p['name'],
                'code': p['code'],
                'order_qty': order_qty,
                'order_wt': order_qty * wt,
                'order_val': p['order_val'],
                'prod_qty': p['prod_qty'],
                'prod_wt': p['prod_qty'] * wt,
                'rej_qty': p['rej_qty'],
                'rej_wt': p['rej_qty'] * wt,
                'stock': p['stock'],
                'disp_qty': disp_qty,
                'disp_wt': disp_qty * wt,
                'disp_amt': p['disp_amt'],
                'pend_qty': pend_qty,
                'pend_wt': pend_qty * wt,
                'pend_amt': max(0.0, p['order_val'] - p['disp_amt']),
                'order_complete': round(order_complete, 2),
            })
            sr_no += 1

        return rows
