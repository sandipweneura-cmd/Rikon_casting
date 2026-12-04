# -*- coding: utf-8 -*-
from odoo import api, fields, models

class CastingStockSummaryReport(models.AbstractModel):
    _name = 'casting.stock.summary.report'
    _description = 'Stock Summary Report'

    @api.model
    def get_stock_summary_data(self, date_from, date_to):
        """
        Returns stock summary entries per casting product between date_from and date_to (format: 'YYYY-MM-DD').
        Calculates Opening Stock, OK Qty, Closing Stock, Values, and Pending statuses.
        """
        cr = self.env.cr

        # 1. Fetch all product templates that are castings
        products = self.env['product.template'].search([('casting_ok', '=', True)])
        product_map = {}
        for p in products:
            product_map[p.id] = {
                'id': p.id,
                'name': p.name or '',
                'code': p.default_code or '',
                'current_stock': p.qty_available or 0.0,
                'rate': p.list_price or p.standard_price or 0.0,
                'order_qty': 0.0,
                'prod_qty': 0.0,
                'inhouse_rej': 0.0,
                'cust_rej': 0.0,
                'dispatch': 0.0,
                'inflow_after': 0.0,
                'outflow_after': 0.0,
            }

        if not product_map:
            return []

        # 2. Query net inflow/outflow after date_from to compute opening stock
        cr.execute("""
            SELECT 
                pp.product_tmpl_id AS casting_id,
                SUM(CASE WHEN sl_dest.usage = 'internal' AND sl_src.usage != 'internal' THEN sm.quantity ELSE 0.0 END) AS inflow,
                SUM(CASE WHEN sl_src.usage = 'internal' AND sl_dest.usage != 'internal' THEN sm.quantity ELSE 0.0 END) AS outflow
            FROM stock_move sm
            JOIN product_product pp ON sm.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            JOIN stock_location sl_src ON sm.location_id = sl_src.id
            JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
            WHERE sm.state = 'done'
              AND pt.casting_ok = true
              AND sm.date >= %(date_from)s
            GROUP BY pp.product_tmpl_id
        """, {'date_from': date_from})
        for r in cr.dictfetchall():
            cid = r['casting_id']
            if cid in product_map:
                product_map[cid]['inflow_after'] = float(r['inflow'] or 0.0)
                product_map[cid]['outflow_after'] = float(r['outflow'] or 0.0)

        # 3. Query confirmed Order Qty in the range [date_from, date_to]
        cr.execute("""
            SELECT 
                pp.product_tmpl_id AS casting_id,
                SUM(COALESCE(sol.product_uom_qty, 0.0)) AS order_qty
            FROM sale_order_line sol
            JOIN sale_order so ON sol.order_id = so.id
            JOIN product_product pp ON sol.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            WHERE so.state IN ('sale', 'done')
              AND pt.casting_ok = true
              AND so.date_order::date >= %(date_from)s::date
              AND so.date_order::date <= %(date_to)s::date
            GROUP BY pp.product_tmpl_id
        """, {'date_from': date_from, 'date_to': date_to})
        for r in cr.dictfetchall():
            cid = r['casting_id']
            if cid in product_map:
                product_map[cid]['order_qty'] = float(r['order_qty'] or 0.0)

        # 4. Query moves in range to compute Prod. Qty, Inhouse Rej. Qty, Customer Rej. Qty, and Dispatches
        cr.execute("""
            SELECT 
                pp.product_tmpl_id AS casting_id,
                SUM(CASE WHEN sl_src.usage = 'production' AND sl_dest.usage = 'internal' THEN sm.quantity ELSE 0.0 END) AS prod_qty,
                SUM(CASE WHEN sl_src.usage = 'internal' AND sm.scrap_id IS NOT NULL THEN sm.quantity ELSE 0.0 END) AS inhouse_rej,
                SUM(CASE WHEN sl_src.usage = 'customer' AND sl_dest.usage = 'internal' THEN sm.quantity ELSE 0.0 END) AS cust_rej,
                SUM(CASE WHEN sl_src.usage = 'internal' AND sl_dest.usage = 'customer' THEN sm.quantity ELSE 0.0 END) AS dispatch
            FROM stock_move sm
            JOIN product_product pp ON sm.product_id = pp.id
            JOIN product_template pt ON pp.product_tmpl_id = pt.id
            JOIN stock_location sl_src ON sm.location_id = sl_src.id
            JOIN stock_location sl_dest ON sm.location_dest_id = sl_dest.id
            WHERE sm.state = 'done'
              AND pt.casting_ok = true
              AND sm.date::date >= %(date_from)s::date
              AND sm.date::date <= %(date_to)s::date
            GROUP BY pp.product_tmpl_id
        """, {'date_from': date_from, 'date_to': date_to})
        for r in cr.dictfetchall():
            cid = r['casting_id']
            if cid in product_map:
                product_map[cid]['prod_qty'] = float(r['prod_qty'] or 0.0)
                product_map[cid]['inhouse_rej'] = float(r['inhouse_rej'] or 0.0)
                product_map[cid]['cust_rej'] = float(r['cust_rej'] or 0.0)
                product_map[cid]['dispatch'] = float(r['dispatch'] or 0.0)

        # 5. Process entries and construct result list
        rows = []
        sr_no = 1
        sorted_keys = sorted(product_map.keys(), key=lambda k: (product_map[k]['code'], product_map[k]['name']))
        for cid in sorted_keys:
            p = product_map[cid]
            opening = max(0.0, p['current_stock'] - p['inflow_after'] + p['outflow_after'])
            
            prod_qty = p['prod_qty']
            inhouse_rej = p['inhouse_rej']
            cust_rej = p['cust_rej']
            dispatch = p['dispatch']
            order_qty = p['order_qty']
            rate = p['rate']

            ok_qty = max(0.0, prod_qty - inhouse_rej)
            closing = max(0.0, opening + ok_qty + cust_rej - dispatch)

            rows.append({
                'id': p['id'],
                'sr_no': sr_no,
                'name': p['name'],
                'code': p['code'],
                'opening': opening,
                'order_qty': order_qty,
                'prod_qty': prod_qty,
                'inhouse_rej': inhouse_rej,
                'cust_rej': cust_rej,
                'ok_qty': ok_qty,
                'rate': rate,
                'pending_production': max(0.0, order_qty - ok_qty),
                'dispatch': dispatch,
                'closing': closing,
                'pending_dispatch': max(0.0, order_qty - dispatch),
                'closing_value': closing * rate,
            })
            sr_no += 1

        return rows
