# -*- coding: utf-8 -*-
from datetime import datetime, timedelta
import pytz
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class CastingDashboardService(models.AbstractModel):
    _name = "casting.dashboard.service"
    _description = "Casting Dashboard Service"

    @api.model
    def get_dashboard_data(self, filters=None):
        """
        Retrieves aggregated real database dashboard data for all 5 sub-dashboards.
        """
        if filters is None:
            filters = {}

        # Parse date range boundaries in UTC
        start_dt, end_dt = self._get_date_range(filters)
        
        # Calculate previous period boundaries
        prev_start_dt, prev_end_dt = self._get_prev_date_range(start_dt, end_dt)

        # 1. Executive Dashboard Data
        exec_data = self._get_executive_data(start_dt, end_dt, filters)

        # 2. Sales Dashboard Data
        sales_data = self._get_sales_data(start_dt, end_dt, prev_start_dt, prev_end_dt)

        # 3. Purchase Dashboard Data
        purchase_data = self._get_purchase_data(start_dt, end_dt, prev_start_dt, prev_end_dt)

        # 4. Production Dashboard Data
        production_data = self._get_production_data(start_dt, end_dt, prev_start_dt, prev_end_dt)

        # 5. Inquiry Dashboard Data
        inquiry_data = self._get_inquiry_data(start_dt, end_dt)

        # Generate filters structure for UI dropdowns
        current_year = datetime.now().year
        available_years = list(range(current_year, current_year - 6, -1))

        return {
            "executive_dashboard": exec_data,
            "sales_dashboard": sales_data,
            "purchase_dashboard": purchase_data,
            "production_dashboard": production_data,
            "inquiry_dashboard": inquiry_data,
            "filters": {
                "years": available_years,
                "months": [
                    {"value": 1, "name": "January"},
                    {"value": 2, "name": "February"},
                    {"value": 3, "name": "March"},
                    {"value": 4, "name": "April"},
                    {"value": 5, "name": "May"},
                    {"value": 6, "name": "June"},
                    {"value": 7, "name": "July"},
                    {"value": 8, "name": "August"},
                    {"value": 9, "name": "September"},
                    {"value": 10, "name": "October"},
                    {"value": 11, "name": "November"},
                    {"value": 12, "name": "December"}
                ]
            }
        }

    def _get_prev_date_range(self, start_dt, end_dt):
        if start_dt and end_dt:
            delta = end_dt - start_dt
            prev_start = start_dt - delta - timedelta(days=1)
            prev_end = end_dt - delta - timedelta(days=1)
            return prev_start, prev_end
        else:
            tz_name = self.env.user.tz or "UTC"
            tz = pytz.timezone(tz_name)
            now_local = datetime.now(pytz.utc).astimezone(tz)
            first_this_month = now_local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            end_local = first_this_month - timedelta(microseconds=1)
            start_local = end_local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            return start_local.astimezone(pytz.utc).replace(tzinfo=None), end_local.astimezone(pytz.utc).replace(tzinfo=None)

    def _get_date_range(self, filters):
        """
        Calculates UTC start and end datetimes based on the client filters.
        """
        tz_name = self.env.user.tz or "UTC"
        tz = pytz.timezone(tz_name)
        now_local = datetime.now(pytz.utc).astimezone(tz)

        time_filter = filters.get("time_filter", "this_month")
        start_dt = None
        end_dt = None

        if time_filter == "today":
            start_local = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
            end_local = start_local + timedelta(days=1) - timedelta(microseconds=1)
            start_dt = start_local.astimezone(pytz.utc).replace(tzinfo=None)
            end_dt = end_local.astimezone(pytz.utc).replace(tzinfo=None)

        elif time_filter == "yesterday":
            start_local = (now_local - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            end_local = start_local + timedelta(days=1) - timedelta(microseconds=1)
            start_dt = start_local.astimezone(pytz.utc).replace(tzinfo=None)
            end_dt = end_local.astimezone(pytz.utc).replace(tzinfo=None)

        elif time_filter == "this_week":
            start_local = (now_local - timedelta(days=now_local.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
            end_local = start_local + timedelta(days=7) - timedelta(microseconds=1)
            start_dt = start_local.astimezone(pytz.utc).replace(tzinfo=None)
            end_dt = end_local.astimezone(pytz.utc).replace(tzinfo=None)

        elif time_filter == "last_week":
            start_local = (now_local - timedelta(days=now_local.weekday() + 7)).replace(hour=0, minute=0, second=0, microsecond=0)
            end_local = start_local + timedelta(days=7) - timedelta(microseconds=1)
            start_dt = start_local.astimezone(pytz.utc).replace(tzinfo=None)
            end_dt = end_local.astimezone(pytz.utc).replace(tzinfo=None)

        elif time_filter == "this_month":
            start_local = now_local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if start_local.month == 12:
                next_month = start_local.replace(year=start_local.year + 1, month=1)
            else:
                next_month = start_local.replace(month=start_local.month + 1)
            end_local = next_month - timedelta(microseconds=1)
            start_dt = start_local.astimezone(pytz.utc).replace(tzinfo=None)
            end_dt = end_local.astimezone(pytz.utc).replace(tzinfo=None)

        elif time_filter == "last_month":
            first_this_month = now_local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            end_local = first_this_month - timedelta(microseconds=1)
            start_local = end_local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            start_dt = start_local.astimezone(pytz.utc).replace(tzinfo=None)
            end_dt = end_local.astimezone(pytz.utc).replace(tzinfo=None)

        elif time_filter == "this_year":
            start_local = now_local.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            end_local = start_local.replace(year=start_local.year + 1) - timedelta(microseconds=1)
            start_dt = start_local.astimezone(pytz.utc).replace(tzinfo=None)
            end_dt = end_local.astimezone(pytz.utc).replace(tzinfo=None)

        elif time_filter == "last_year":
            start_local = now_local.replace(year=now_local.year - 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            end_local = start_local.replace(year=start_local.year + 1) - timedelta(microseconds=1)
            start_dt = start_local.astimezone(pytz.utc).replace(tzinfo=None)
            end_dt = end_local.astimezone(pytz.utc).replace(tzinfo=None)

        elif time_filter == "custom":
            start_str = filters.get("start_date")
            end_str = filters.get("end_date")
            if start_str:
                try:
                    start_local = datetime.strptime(start_str, "%Y-%m-%d")
                    start_local = tz.localize(start_local)
                    start_dt = start_local.astimezone(pytz.utc).replace(tzinfo=None)
                except ValueError:
                    pass
            if end_str:
                try:
                    end_local = datetime.strptime(end_str, "%Y-%m-%d").replace(hour=23, minute=59, second=59, microsecond=999999)
                    end_local = tz.localize(end_local)
                    end_dt = end_local.astimezone(pytz.utc).replace(tzinfo=None)
                except ValueError:
                    pass

        # Fine-grained month/year/day overrides if active
        year_val = filters.get("year")
        month_val = filters.get("month")
        day_val = filters.get("day")

        if year_val and year_val != "all":
            y = int(year_val)
            if month_val and month_val != "all":
                m = int(month_val)
                if day_val and day_val != "all":
                    d = int(day_val)
                    try:
                        start_local = datetime(y, m, d, 0, 0, 0)
                        end_local = datetime(y, m, d, 23, 59, 59, 999999)
                    except ValueError:
                        start_local = datetime(y, m, 1, 0, 0, 0)
                        end_local = datetime(y, m+1, 1, 0, 0, 0) - timedelta(microseconds=1)
                else:
                    start_local = datetime(y, m, 1, 0, 0, 0)
                    if m == 12:
                        end_local = datetime(y + 1, 1, 1, 0, 0, 0) - timedelta(microseconds=1)
                    else:
                        end_local = datetime(y, m + 1, 1, 0, 0, 0) - timedelta(microseconds=1)
            else:
                start_local = datetime(y, 1, 1, 0, 0, 0)
                end_local = datetime(y + 1, 1, 1, 0, 0, 0) - timedelta(microseconds=1)

            start_local = tz.localize(start_local)
            end_local = tz.localize(end_local)
            start_dt = start_local.astimezone(pytz.utc).replace(tzinfo=None)
            end_dt = end_local.astimezone(pytz.utc).replace(tzinfo=None)

        return start_dt, end_dt

    def _get_executive_data(self, start_dt, end_dt, filters=None):
        now = datetime.now()
        yesterday_start = datetime(now.year, now.month, now.day) - timedelta(days=1)
        yesterday_end = yesterday_start + timedelta(days=1) - timedelta(seconds=1)
        
        month_start = datetime(now.year, now.month, 1)
        if now.month == 12:
            month_end = datetime(now.year + 1, 1, 1) - timedelta(seconds=1)
        else:
            month_end = datetime(now.year, now.month + 1, 1) - timedelta(seconds=1)
            
        year_start = datetime(now.year, 1, 1)
        year_end = datetime(now.year + 1, 1, 1) - timedelta(seconds=1)

        cur_start = start_dt or month_start
        cur_end = end_dt or month_end

        tf = filters.get("time_filter") if filters else "this_month"
        period_label_map = {
            "today": "Today",
            "yesterday": "Yesterday",
            "this_week": "This Week",
            "last_week": "Last Week",
            "this_month": "This Month",
            "last_month": "Last Month",
            "this_year": "This Year",
            "last_year": "Last Year",
            "custom": "Custom Range"
        }
        period_label = period_label_map.get(tf, "Selected Period")
        
        # 1. Sales
        sale_exists = 'sale.order' in self.env
        def get_sales_sum(s_date, e_date):
            if not sale_exists or not s_date or not e_date: return 0.0
            orders = self.env['sale.order'].search([('state', 'in', ['sale', 'done']), ('date_order', '>=', s_date), ('date_order', '<=', e_date)])
            return sum(orders.mapped('amount_total'))
            
        yesterday_sales = get_sales_sum(yesterday_start, yesterday_end)
        month_sales = get_sales_sum(cur_start, cur_end)
        year_sales = get_sales_sum(year_start, year_end)
        
        # 2. Purchase
        purchase_exists = 'purchase.order' in self.env
        def get_purchase_sum(s_date, e_date):
            if not purchase_exists or not s_date or not e_date: return 0.0
            orders = self.env['purchase.order'].search([('state', 'in', ['purchase', 'done']), ('date_order', '>=', s_date), ('date_order', '<=', e_date)])
            return sum(orders.mapped('amount_total'))
            
        yesterday_purchase = get_purchase_sum(yesterday_start, yesterday_end)
        month_purchase = get_purchase_sum(cur_start, cur_end)
        year_purchase = get_purchase_sum(year_start, year_end)
        
        # 3. Production (Casting Produced in tons)
        melt_exists = 'casting.melting.entry' in self.env
        def get_prod_sum(s_date, e_date):
            if not melt_exists or not s_date or not e_date: return 0.0
            entries = self.env['casting.melting.entry'].search([('state', '=', 'registered'), ('date', '>=', s_date.date()), ('date', '<=', e_date.date())])
            return round(sum(entries.mapped('net_wt')) / 1000.0, 3)
            
        yesterday_production = get_prod_sum(yesterday_start, yesterday_end)
        month_production = get_prod_sum(cur_start, cur_end)
        year_production = get_prod_sum(year_start, year_end)
        
        # 4. Rejection (in tons)
        def get_rej_sum(s_date, e_date):
            if not melt_exists or not s_date or not e_date: return 0.0
            entries = self.env['casting.melting.entry'].search([('state', '=', 'registered'), ('date', '>=', s_date.date()), ('date', '<=', e_date.date())])
            return round(sum(entries.mapped('rej_weight')) / 1000.0, 3)
            
        yesterday_rejection = get_rej_sum(yesterday_start, yesterday_end)
        month_rejection = get_rej_sum(cur_start, cur_end)
        year_rejection = get_rej_sum(year_start, year_end)
            
        # Daily sales trend
        daily_labels = [str(i) for i in range(1, 32)]
        daily_values = [0.0] * 31
        if sale_exists:
            self.env.cr.execute("""
                SELECT EXTRACT(DAY FROM date_order)::integer as day_num, SUM(amount_total) as amount
                FROM sale_order
                WHERE state IN ('sale', 'done') AND date_order >= %s AND date_order <= %s
                GROUP BY day_num
            """, (cur_start, cur_end))
            for r in self.env.cr.dictfetchall():
                day_idx = r['day_num'] - 1
                if 0 <= day_idx < 31:
                    daily_values[day_idx] = float(r['amount'] or 0) / 100000.0 # in lacs
            
        # Production Month Wise Detail table
        production_months_detail = []
        if melt_exists:
            melt_domain = [('state', '=', 'registered')]
            if start_dt and end_dt:
                melt_domain.extend([('date', '>=', start_dt.date()), ('date', '<=', end_dt.date())])
            all_melts = self.env['casting.melting.entry'].search(melt_domain)
            months_grouped = {}
            for m in all_melts:
                if not m.date:
                    continue
                m_name = m.date.strftime("%B")
                m_num = (m.date.year, m.date.month)
                if m_num not in months_grouped:
                    months_grouped[m_num] = {
                        "month_name": m_name,
                        "year": m.date.year,
                        "month": m.date.month,
                        "count": 0,
                        "ok_wt": 0.0,
                        "rej_wt": 0.0,
                        "start_date": m.date.replace(day=1),
                    }
                months_grouped[m_num]["count"] += 1
                months_grouped[m_num]["ok_wt"] += m.net_wt
                months_grouped[m_num]["rej_wt"] += m.rej_weight
                
            for m_num, stats in sorted(months_grouped.items(), key=lambda x: x[0], reverse=True):
                m_start = stats["start_date"]
                if m_start.month == 12:
                    m_end = m_start.replace(year=m_start.year + 1, month=1, day=1) - timedelta(days=1)
                else:
                    m_end = m_start.replace(month=m_start.month + 1, day=1) - timedelta(days=1)

                # Real production & rejection Qty from casting.production.entry if exists
                prod_qty = stats["count"]
                rej_qty = 0
                if 'casting.production.entry' in self.env:
                    p_domain = [('state', '=', 'registered')]
                    if start_dt and end_dt:
                        p_domain.extend([('date', '>=', start_dt.date()), ('date', '<=', end_dt.date())])
                    else:
                        p_domain.extend([('date', '>=', m_start), ('date', '<=', m_end)])
                    p_entries = self.env['casting.production.entry'].search(p_domain)
                    if p_entries:
                        total_p_qty = int(sum(p_entries.mapped('qty')))
                        if total_p_qty > 0:
                            prod_qty = total_p_qty
                    rej_qty = int(sum(p_entries.mapped('rej_qty')))

                # Real Party Rejection (Customer Refunds) in month
                party_rej_qty = 0
                party_rej_wt = 0.0
                if 'account.move' in self.env:
                    refund_domain = [('move_type', '=', 'out_refund'), ('state', '=', 'posted')]
                    if start_dt and end_dt:
                        refund_domain.extend([('invoice_date', '>=', start_dt.date()), ('invoice_date', '<=', end_dt.date())])
                    else:
                        refund_domain.extend([('invoice_date', '>=', m_start), ('invoice_date', '<=', m_end)])
                    refunds = self.env['account.move'].search(refund_domain)
                    party_rej_qty = len(refunds)
                    party_rej_wt = round(sum(l.quantity * (l.product_id.spec_after_fettling_weight or 15.0) for l in refunds.invoice_line_ids), 2)

                # Real Dispatches in month (checking stock.move, account.move, sale.order.line)
                dispatch_qty = 0.0
                dispatch_wt = 0.0

                # 1. Try stock.move (completed customer deliveries)
                if 'stock.move' in self.env:
                    sm_domain = [('state', '=', 'done'), ('location_id.usage', '=', 'internal'), ('location_dest_id.usage', '=', 'customer')]
                    if start_dt and end_dt:
                        sm_domain.extend([('date', '>=', start_dt), ('date', '<=', end_dt)])
                    else:
                        sm_domain.extend([('date', '>=', datetime.combine(m_start, datetime.min.time())), ('date', '<=', datetime.combine(m_end, datetime.max.time()))])
                    moves = self.env['stock.move'].search(sm_domain)
                    if moves:
                        dispatch_qty = round(sum(m.quantity for m in moves), 2)
                        dispatch_wt = round(sum(m.quantity * (m.product_id.spec_after_fettling_weight or m.product_id.spec_invoice_weight or 0.0) for m in moves), 2)

                # 2. If no stock moves, try account.move (Customer Invoices)
                if dispatch_qty == 0 and 'account.move' in self.env:
                    inv_domain = [('move_type', '=', 'out_invoice'), ('state', 'in', ['posted', 'draft'])]
                    if start_dt and end_dt:
                        inv_domain.extend(['|', ('invoice_date', '>=', start_dt.date()), ('date', '>=', start_dt.date()), '|', ('invoice_date', '<=', end_dt.date()), ('date', '<=', end_dt.date())])
                    else:
                        inv_domain.extend(['|', ('invoice_date', '>=', m_start), ('date', '>=', m_start), '|', ('invoice_date', '<=', m_end), ('date', '<=', m_end)])
                    invoices = self.env['account.move'].search(inv_domain)
                    if invoices:
                        inv_lines = invoices.invoice_line_ids.filtered(lambda l: not l.display_type and l.product_id)
                        dispatch_qty = round(sum(l.quantity for l in inv_lines), 2)
                        dispatch_wt = round(sum(l.quantity * (l.product_id.spec_after_fettling_weight or l.product_id.spec_invoice_weight or 0.0) for l in inv_lines), 2)

                # 3. Fallback to sale.order.line if dispatches are tracked via sales orders
                if dispatch_qty == 0 and 'sale.order.line' in self.env:
                    so_domain = [('order_id.state', 'in', ['sale', 'done'])]
                    if start_dt and end_dt:
                        so_domain.extend([('order_id.date_order', '>=', start_dt), ('order_id.date_order', '<=', end_dt)])
                    else:
                        so_domain.extend([('order_id.date_order', '>=', datetime.combine(m_start, datetime.min.time())), ('order_id.date_order', '<=', datetime.combine(m_end, datetime.max.time()))])
                    so_lines = self.env['sale.order.line'].search(so_domain)
                    if so_lines:
                        dispatch_qty = round(sum((l.qty_delivered or l.product_uom_qty) for l in so_lines if l.product_id), 2)
                        dispatch_wt = round(sum(((l.qty_delivered or l.product_uom_qty) * (l.product_id.spec_after_fettling_weight or l.product_id.spec_invoice_weight or 0.0)) for l in so_lines if l.product_id), 2)

                production_months_detail.append({
                    "month": stats["month_name"],
                    "prod_qty": prod_qty,
                    "prod_wt": round(stats["ok_wt"], 2),
                    "rej_qty": rej_qty,
                    "rej_wt": round(stats["rej_wt"], 2),
                    "party_rej_qty": party_rej_qty,
                    "party_rej_wt": party_rej_wt,
                    "dispatch_qty": dispatch_qty,
                    "dispatch_wt": dispatch_wt
                })
        
        # Rejection Reasons %
        reason_counts = {}
        REASON_LABEL_MAP = {
            "bc": "SAND DROP", "bh": "SHRINKAGE", "bi": "COLD", "bm": "BLOW HOLES",
            "cd": "MOULD SHIFT", "fd": "FETTLING DAMAGE", "chem": "CHEMICAL DEFECT",
            "crk": "CRACK", "cs": "COLD SHUT", "em": "EXTRA METAL", "exmc": "EXTRA METAL ON CORE",
            "hh": "PIN HOLE", "inc": "SAND INCLUSION", "kd": "SLAG INCLUSION",
            "blow_hole": "BLOW HOLES", "blow_holes": "BLOW HOLES", "sand_inclusion": "SAND INCLUSION",
            "pin_hole": "PIN HOLE", "crack": "CRACK", "shrinkage": "SHRINKAGE",
            "slag_inclusion": "SLAG INCLUSION", "cold_shut": "COLD SHUT", "misrun": "MISRUN",
            "pour_short": "POUR SHORT", "extra_metal": "EXTRA METAL", "cold": "COLD",
            "mould_shift": "MOULD SHIFT", "fettling_damage": "FETTLING DAMAGE", "other": "OTHER"
        }

        prod_exists = 'casting.production.entry' in self.env
        if prod_exists:
            p_domain = [('state', '=', 'registered'), ('rej_qty', '>', 0)]
            if start_dt and end_dt:
                p_domain.extend([('date', '>=', start_dt.date()), ('date', '<=', end_dt.date())])
            entries = self.env['casting.production.entry'].search(p_domain)
            for pe in entries:
                for code in ["bc", "bh", "bi", "bm", "cd", "fd", "chem", "crk", "cs", "em", "exmc", "hh", "inc", "kd"]:
                    val = getattr(pe, f"rej_{code}", 0.0) or 0.0
                    if val > 0:
                        lbl = REASON_LABEL_MAP.get(code, code.upper())
                        reason_counts[lbl] = reason_counts.get(lbl, 0.0) + val
                
                for line in getattr(pe, 'casting_rejection_line_ids', []):
                    if line.reason and line.rej_qty > 0:
                        lbl = REASON_LABEL_MAP.get(line.reason, line.reason.replace('_', ' ').upper())
                        reason_counts[lbl] = reason_counts.get(lbl, 0.0) + line.rej_qty

                for line in getattr(pe, 'core_rejection_line_ids', []):
                    if line.reason and line.rej_qty > 0:
                        lbl = REASON_LABEL_MAP.get(line.reason, line.reason.replace('_', ' ').upper())
                        reason_counts[lbl] = reason_counts.get(lbl, 0.0) + line.rej_qty

        tot_rejs = sum(reason_counts.values())
        rejection_reasons = {}
        if tot_rejs > 0:
            rejection_reasons = {k: round((v / tot_rejs) * 100.0, 2) for k, v in reason_counts.items() if v > 0}
        
        return {
            "kpis": {
                "period_label": period_label,
                "yesterday_sales": yesterday_sales,
                "month_sales": month_sales,
                "year_sales": year_sales,
                "yesterday_purchase": yesterday_purchase,
                "month_purchase": month_purchase,
                "year_purchase": year_purchase,
                "yesterday_production": yesterday_production,
                "month_production": month_production,
                "year_production": year_production,
                "yesterday_rejection": yesterday_rejection,
                "month_rejection": month_rejection,
                "year_rejection": year_rejection
            },
            "daily_sales_chart": {
                "labels": daily_labels,
                "values": daily_values
            },
            "production_detail_table": production_months_detail,
            "rejection_reasons_chart": {
                "labels": list(rejection_reasons.keys()),
                "values": list(rejection_reasons.values())
            }
        }

    def _get_sales_data(self, start_dt, end_dt, prev_start_dt, prev_end_dt):
        sale_exists = 'sale.order' in self.env
        
        curr_sold_wt = 0.0
        prev_sold_wt = 0.0
        curr_turnover = 0.0
        prev_turnover = 0.0
        curr_turnover_rs = 0.0
        prev_turnover_rs = 0.0
        
        if sale_exists:
            curr_orders = self.env['sale.order'].search([
                ('state', 'in', ['sale', 'done']),
                ('date_order', '>=', start_dt),
                ('date_order', '<=', end_dt)
            ] if start_dt and end_dt else [('state', 'in', ['sale', 'done'])])
            curr_lines = self.env['sale.order.line'].search([('order_id', 'in', curr_orders.ids)])
            
            curr_sold_wt = round(sum(l.product_uom_qty * (l.product_id.spec_after_fettling_weight or 15.0) for l in curr_lines) / 1000.0, 2)
            curr_turnover_rs = sum(curr_lines.mapped('price_subtotal'))
            curr_turnover = round(curr_turnover_rs / 100000.0, 2)
            
            prev_orders = self.env['sale.order'].search([
                ('state', 'in', ['sale', 'done']),
                ('date_order', '>=', prev_start_dt),
                ('date_order', '<=', prev_end_dt)
            ])
            prev_lines = self.env['sale.order.line'].search([('order_id', 'in', prev_orders.ids)])
            
            prev_sold_wt = round(sum(l.product_uom_qty * (l.product_id.spec_after_fettling_weight or 15.0) for l in prev_lines) / 1000.0, 2)
            prev_turnover_rs = sum(prev_lines.mapped('price_subtotal'))
            prev_turnover = round(prev_turnover_rs / 100000.0, 2)

        days_count = max(1, (end_dt - start_dt).days if (start_dt and end_dt) else (datetime.now() - datetime.now().replace(day=1)).days or 1)
        prev_days_count = max(1, (prev_end_dt - prev_start_dt).days if (prev_start_dt and prev_end_dt) else 30)
        avg_sold_wt = round(curr_sold_wt / float(days_count), 2) if curr_sold_wt > 0 else 0.0
        prev_avg_sold_wt = round(prev_sold_wt / float(prev_days_count), 2) if prev_sold_wt > 0 else 0.0
        
        return_month = 0.0
        return_year = 0.0
        return_month_qty = 0
        return_year_qty = 0
        
        if 'account.move' in self.env:
            try:
                # Query credit notes
                refunds = self.env['account.move'].search([
                    ('move_type', '=', 'out_refund'),
                    ('state', '=', 'posted'),
                    ('invoice_date', '>=', start_dt.date()),
                    ('invoice_date', '<=', end_dt.date())
                ] if start_dt and end_dt else [('move_type', '=', 'out_refund'), ('state', '=', 'posted')])
                return_month_qty = len(refunds)
                return_month = round(sum(l.quantity * (l.product_id.spec_after_fettling_weight or 15.0) for l in refunds.invoice_line_ids) / 1000.0, 2)
                
                year_refunds = self.env['account.move'].search([
                    ('move_type', '=', 'out_refund'),
                    ('state', '=', 'posted')
                ])
                return_year_qty = len(year_refunds)
                return_year = round(sum(l.quantity * (l.product_id.spec_after_fettling_weight or 15.0) for l in year_refunds.invoice_line_ids) / 1000.0, 2)
            except Exception:
                pass
                
        pending_orders_ton = 0.0
        pending_orders_qty = 0
        achieved_goal = 0.0
        
        if sale_exists:
            all_sale_lines = self.env['sale.order.line'].search([('state', '=', 'sale')])
            pending_lines = all_sale_lines.filtered(lambda l: l.qty_to_deliver > 0)
            pending_orders_qty = sum(pending_lines.mapped('qty_to_deliver'))
            pending_orders_ton = round(sum(l.qty_to_deliver * (l.product_id.spec_after_fettling_weight or 15.0) for l in pending_lines) / 1000.0, 2)
            
            total_ordered = sum(pending_lines.mapped('product_uom_qty')) or 1.0
            total_delivered = sum(pending_lines.mapped('qty_delivered'))
            achieved_goal = round((total_delivered / total_ordered) * 100.0, 2)
        
        # Top Products Sales Grouping
        top_products = []
        if sale_exists:
            sol_grouped = self.env['sale.order.line']._read_group(
                domain=[('order_id.state', 'in', ['sale', 'done'])],
                groupby=['product_id'],
                aggregates=['price_subtotal:sum']
            )
            sol_grouped = sorted(sol_grouped, key=lambda r: r[1] or 0.0, reverse=True)[:10]
            for prod, total_sales in sol_grouped:
                if prod:
                    top_products.append({
                        "product_name": prod.display_name,
                        "sales": round(total_sales / 100000.0, 2)
                    })
        
        # Domestic vs Export based on company country
        domestic_val = 0.0
        export_val = 0.0
        company_country = self.env.company.country_id
        if sale_exists:
            orders = self.env['sale.order'].search([('state', 'in', ['sale', 'done'])])
            for order in orders:
                partner = order.partner_id
                if partner.country_id == company_country or not partner.country_id:
                    domestic_val += order.amount_total
                else:
                    export_val += order.amount_total
                    
        customer_types = {
            "DOMESTIC": round(domestic_val / 100000.0, 2),
            "EXPORT": round(export_val / 100000.0, 2)
        }
        
        daily_labels = [str(i) for i in range(1, 32)]
        curr_month_sales = [0.0] * 31
        prev_month_sales = [0.0] * 31
        
        if sale_exists:
            self.env.cr.execute("""
                SELECT EXTRACT(DAY FROM date_order)::integer as day_num, SUM(amount_total) as amount
                FROM sale_order
                WHERE state IN ('sale', 'done') AND date_order >= %s AND date_order <= %s
                GROUP BY day_num
            """, (start_dt, end_dt))
            for r in self.env.cr.dictfetchall():
                day_idx = r['day_num'] - 1
                if 0 <= day_idx < 31:
                    curr_month_sales[day_idx] = round(float(r['amount'] or 0.0) / 100000.0, 2)
                    
            self.env.cr.execute("""
                SELECT EXTRACT(DAY FROM date_order)::integer as day_num, SUM(amount_total) as amount
                FROM sale_order
                WHERE state IN ('sale', 'done') AND date_order >= %s AND date_order <= %s
                GROUP BY day_num
            """, (prev_start_dt, prev_end_dt))
            for r in self.env.cr.dictfetchall():
                day_idx = r['day_num'] - 1
                if 0 <= day_idx < 31:
                    prev_month_sales[day_idx] = round(float(r['amount'] or 0.0) / 100000.0, 2)
        
        return {
            "kpis": {
                "curr_sold_wt": curr_sold_wt,
                "prev_sold_wt": prev_sold_wt,
                "avg_sold_wt": avg_sold_wt,
                "prev_avg_sold_wt": prev_avg_sold_wt,
                "curr_turnover": curr_turnover,
                "prev_turnover": prev_turnover,
                "curr_turnover_rs": curr_turnover_rs,
                "prev_turnover_rs": prev_turnover_rs,
                "return_month": return_month,
                "return_year": return_year,
                "return_month_qty": return_month_qty,
                "return_year_qty": return_year_qty,
                "pending_orders_ton": pending_orders_ton,
                "pending_orders_qty": pending_orders_qty,
                "achieved_goal": achieved_goal
            },
            "top_sales_items": {
                "labels": [p["product_name"] for p in top_products],
                "values": [p["sales"] for p in top_products]
            },
            "customer_types_chart": {
                "labels": list(customer_types.keys()),
                "values": list(customer_types.values())
            },
            "daily_sales_comparison": {
                "labels": daily_labels,
                "curr_values": curr_month_sales,
                "prev_values": prev_month_sales
            }
        }

    def _get_purchase_data(self, start_dt, end_dt, prev_start_dt, prev_end_dt):
        purchase_exists = 'purchase.order' in self.env
        purchase_lacs = 0.0
        daily_avg = 0.0
        inward_curr = 0.0
        inward_prev = 0.0
        inward_avg = 0.0
        rm_inventory = 0.0
        pending_po = 0
        
        if purchase_exists:
            curr_orders = self.env['purchase.order'].search([
                ('state', 'in', ['purchase', 'done']),
                ('date_order', '>=', start_dt),
                ('date_order', '<=', end_dt)
            ] if start_dt and end_dt else [('state', 'in', ['purchase', 'done'])])
            curr_lines = self.env['purchase.order.line'].search([('order_id', 'in', curr_orders.ids)])
            
            total_purchase = sum(curr_lines.mapped('price_subtotal'))
            purchase_lacs = round(total_purchase / 100000.0, 2)
            
            days_diff = (end_dt - start_dt).days if (start_dt and end_dt) else 30
            daily_avg = round(purchase_lacs / (days_diff or 1.0), 2)
            
            inward_curr = round(sum(l.qty_received * l.price_unit for l in curr_lines) / 100000.0, 2)
            
            prev_orders = self.env['purchase.order'].search([
                ('state', 'in', ['purchase', 'done']),
                ('date_order', '>=', prev_start_dt),
                ('date_order', '<=', prev_end_dt)
            ])
            prev_lines = self.env['purchase.order.line'].search([('order_id', 'in', prev_orders.ids)])
            inward_prev = round(sum(l.qty_received * l.price_unit for l in prev_lines) / 100000.0, 2)
            inward_avg = round((inward_curr + inward_prev) / 2.0, 2)
            
            pending_po = self.env['purchase.order'].search_count([('state', 'in', ['draft', 'sent', 'to approve'])])

        # Raw material inventory value calculation from stock quants
        if 'stock.quant' in self.env:
            quants = self.env['stock.quant'].search([
                ('location_id.usage', '=', 'internal'),
                ('product_id.categ_id.name', 'ilike', 'Raw')
            ])
            rm_inventory = round(sum(q.quantity * q.product_id.standard_price for q in quants) / 100000.0, 2)

        # Item groups (categories) wise purchase - Group by product_id and map categories in python
        item_groups = {}
        if purchase_exists:
            po_grouped = self.env['purchase.order.line']._read_group(
                domain=[('order_id.state', 'in', ['purchase', 'done'])],
                groupby=['product_id'],
                aggregates=['price_subtotal:sum']
            )
            for prod, total_subtotal in po_grouped:
                if prod:
                    cat_name = prod.categ_id.name or "Uncategorized"
                    val = round(total_subtotal / 100000.0, 2)
                    item_groups[cat_name] = item_groups.get(cat_name, 0.0) + val
        
        # Suppliers delivery delay calculation
        late_suppliers = []
        if 'stock.picking' in self.env:
            self.env.cr.execute("""
                SELECT rp.name as supplier, COUNT(sp.id) as count, AVG(EXTRACT(DAY FROM (sp.date_done - sp.scheduled_date))) as avg_late
                FROM stock_picking sp
                JOIN res_partner rp ON sp.partner_id = rp.id
                JOIN stock_picking_type spt ON sp.picking_type_id = spt.id
                WHERE spt.code = 'incoming' AND sp.state = 'done' AND sp.date_done > sp.scheduled_date
                GROUP BY rp.name
                LIMIT 5
            """)
            for r in self.env.cr.dictfetchall():
                late_suppliers.append({
                    "supplier_name": r["supplier"],
                    "late_count": r["count"],
                    "avg_days": round(float(r["avg_late"] or 0.0), 1)
                })
        
        # Followup open purchases list
        po_followup = []
        if purchase_exists:
            open_pos = self.env['purchase.order'].search([
                ('state', '=', 'purchase'),
                ('invoice_status', '!=', 'invoiced')
            ], order='date_approve desc', limit=5)
            for idx, po in enumerate(open_pos):
                line_codes = po.order_line.mapped('product_id.default_code')
                po_followup.append({
                    "sr_no": idx + 1,
                    "supplier_name": po.partner_id.name,
                    "po_no": po.name,
                    "po_date": po.date_order.strftime("%d %b %y") if po.date_order else "",
                    "delivery_date": po.effective_date.strftime("%d %b %y") if po.effective_date else po.date_planned.strftime("%d %b %y") if po.date_planned else "",
                    "item_code": line_codes[0] if line_codes else ""
                })
        
        # Stock out items
        stock_out = []
        if 'casting.stock.out.item' in self.env:
            try:
                stock_out_records = self.env['casting.stock.out.item'].search([], limit=5)
                for r in stock_out_records:
                    stock_out.append({
                        "item_name": r.item_name or r.product_tmpl_id.name,
                        "item_code": r.item_code,
                        "uom": r.uom_id.name,
                        "stock": r.stock,
                        "safety_stock": r.safety_stock,
                        "pending_po": r.pending_po_qty
                    })
            except Exception:
                pass

        if len(stock_out) < 5 and 'product.product' in self.env:
            try:
                low_prods = self.env['product.product'].search([('is_storable', '=', True)], limit=10)
                for p in low_prods:
                    if len(stock_out) >= 5:
                        break
                    if p.qty_available <= 0:
                        stock_out.append({
                            "item_name": p.display_name,
                            "item_code": p.default_code or "-",
                            "uom": p.uom_id.name or "Units",
                            "stock": round(p.qty_available, 2),
                            "safety_stock": 10.0,
                            "pending_po": 0
                        })
            except Exception:
                pass
        
        return {
            "kpis": {
                "purchase_lacs": purchase_lacs,
                "daily_avg": daily_avg,
                "inward_curr": inward_curr,
                "inward_prev": inward_prev,
                "inward_avg": inward_avg,
                "rm_inventory": rm_inventory,
                "pending_po": pending_po
            },
            "item_groups_chart": {
                "labels": list(item_groups.keys()),
                "values": list(item_groups.values())
            },
            "late_suppliers": late_suppliers,
            "po_followup": po_followup,
            "stock_out": stock_out
        }

    def _get_production_data(self, start_dt, end_dt, prev_start_dt, prev_end_dt):
        melt_exists = 'casting.melting.entry' in self.env
        
        casting_produced_month = 0.0
        casting_produced_prev = 0.0
        casting_rej_month = 0.0
        casting_rej_prev = 0.0
        pouring = 0.0
        net_wt = 0.0
        rr = 0.0
        yield_percent = 0.0
        unit_consumed_curr = 0.0
        unit_consumed_prev = 0.0
        
        if melt_exists:
            curr_melts = self.env['casting.melting.entry'].search([
                ('state', '=', 'registered'),
                ('date', '>=', start_dt.date() if start_dt else datetime.now().date().replace(day=1)),
                ('date', '<=', end_dt.date() if end_dt else datetime.now().date())
            ])
            casting_produced_month = round(sum(curr_melts.mapped('net_wt')) / 1000.0, 3)
            casting_rej_month = round(sum(curr_melts.mapped('rej_weight')) / 1000.0, 3)
            pouring = round(sum(curr_melts.mapped('total_pour')) / 1000.0, 3)
            net_wt = round(sum(curr_melts.mapped('net_wt')) / 1000.0, 3)
            rr = round(sum(curr_melts.mapped('rr')) / 1000.0, 3)
            total_charging = sum(curr_melts.mapped('total_charging_qty'))
            yield_percent = round((net_wt / (total_charging / 1000.0)) * 100.0, 2) if total_charging > 0.0 else 0.0
            unit_consumed_curr = sum(curr_melts.mapped('unit_consumed'))
            
            prev_melts = self.env['casting.melting.entry'].search([
                ('state', '=', 'registered'),
                ('date', '>=', prev_start_dt.date()),
                ('date', '<=', prev_end_dt.date())
            ])
            casting_produced_prev = round(sum(prev_melts.mapped('net_wt')) / 1000.0, 3)
            casting_rej_prev = round(sum(prev_melts.mapped('rej_weight')) / 1000.0, 3)
            unit_consumed_prev = sum(prev_melts.mapped('unit_consumed'))

        days_count = max(1, (end_dt - start_dt).days if (start_dt and end_dt) else (datetime.now() - datetime.now().replace(day=1)).days or 1)
        prev_days_count = max(1, (prev_end_dt - prev_start_dt).days if (prev_start_dt and prev_end_dt) else 30)
        casting_produced_avg = round(casting_produced_month / float(days_count), 2) if casting_produced_month > 0 else 0.0
        casting_produced_prev_avg = round(casting_produced_prev / float(prev_days_count), 2) if casting_produced_prev > 0 else 0.0
        
        casting_rej_percent = round((casting_rej_month / (casting_produced_month or 1.0)) * 100, 2) if casting_produced_month > 0 else 0.0
        casting_rej_prev_percent = round((casting_rej_prev / (casting_produced_prev or 1.0)) * 100, 2) if casting_produced_prev > 0 else 0.0

        # Daily production line chart data
        daily_labels = []
        daily_production = []
        if melt_exists:
            curr_melts = self.env['casting.melting.entry'].search([
                ('state', '=', 'registered'),
                ('date', '>=', start_dt.date() if start_dt else (datetime.now() - timedelta(days=15)).date()),
                ('date', '<=', end_dt.date() if end_dt else datetime.now().date())
            ])
            date_grouped = {}
            for m in curr_melts:
                date_grouped[m.date] = date_grouped.get(m.date, 0.0) + m.net_wt
            for d in sorted(date_grouped.keys()):
                daily_labels.append(d.strftime("%d %b"))
                daily_production.append(date_grouped[d])
        
        # Top rejected casting product
        top_rejected = []
        prod_exists = 'casting.production.entry' in self.env
        if prod_exists:
            entries = self.env['casting.production.entry'].search([('rej_qty', '>', 0)])
            grouped = {}
            for e in entries:
                casting_tmpl = e.casting_id
                if casting_tmpl:
                    grouped[casting_tmpl] = grouped.get(casting_tmpl, 0.0) + e.rej_weight
            sorted_rejected = sorted(grouped.items(), key=lambda x: x[1], reverse=True)[:10]
            for casting_tmpl, rej_wt in sorted_rejected:
                top_rejected.append({
                    "casting_name": casting_tmpl.name,
                    "wt": float(rej_wt)
                })
        
        # Pending Production from mrp.production (if active) or casting.production.entry
        pending_production = []
        mrp_exists = 'mrp.production' in self.env
        if mrp_exists:
            pending_mos = self.env['mrp.production'].search([('state', 'in', ['confirmed', 'progress'])], limit=10)
            for mo in pending_mos:
                pending_production.append({
                    "casting_name": mo.product_id.name,
                    "casting_code": mo.product_id.default_code or "-",
                    "pending_qty": mo.product_qty - mo.qty_produced,
                    "pending_wt": round((mo.product_qty - mo.qty_produced) * (mo.product_id.spec_after_fettling_weight or 15.0) / 1000.0, 2)
                })
        if not pending_production and prod_exists:
            p_entries = self.env['casting.production.entry'].search([('state', '=', 'registered'), ('stage', '!=', 'finish_goods')], limit=10)
            for pe in p_entries:
                p_qty = getattr(pe, 'qty', 1.0) or 1.0
                pending_production.append({
                    "casting_name": pe.casting_id.display_name if pe.casting_id else pe.name,
                    "casting_code": pe.casting_id.default_code if (pe.casting_id and pe.casting_id.default_code) else pe.name,
                    "pending_qty": p_qty,
                    "pending_wt": round(p_qty * (pe.casting_id.spec_after_fettling_weight or 15.0) / 1000.0, 2)
                })
        
        monthly_melting = []
        if melt_exists:
            all_melts = self.env['casting.melting.entry'].search([('state', '=', 'registered')])
            months_grouped = {}
            for m in all_melts:
                m_label = m.date.strftime("%B, %Y")
                m_num = m.date.month
                y_num = m.date.year
                key = (y_num, m_num, m_label)
                if key not in months_grouped:
                    months_grouped[key] = {
                        "melting": 0.0,
                        "pouring": 0.0,
                        "ok_wt": 0.0,
                        "rej_wt": 0.0,
                        "rej_per_list": [],
                        "unit_per_list": [],
                        "rr_ton": 0.0,
                        "yield_per_list": []
                    }
                months_grouped[key]["melting"] += m.total_charging_qty
                months_grouped[key]["pouring"] += m.total_pour
                months_grouped[key]["ok_wt"] += m.net_wt
                months_grouped[key]["rej_wt"] += m.rej_weight
                months_grouped[key]["rej_per_list"].append(m.rej_percent)
                months_grouped[key]["unit_per_list"].append(m.unit_per_ton)
                months_grouped[key]["rr_ton"] += m.rr
                months_grouped[key]["yield_per_list"].append(m.yield_percent)
                
            for (y_num, m_num, m_label), stats in sorted(months_grouped.items(), reverse=True):
                avg_rej = sum(stats["rej_per_list"]) / len(stats["rej_per_list"]) if stats["rej_per_list"] else 0.0
                avg_unit = sum(stats["unit_per_list"]) / len(stats["unit_per_list"]) if stats["unit_per_list"] else 0.0
                avg_yield = sum(stats["yield_per_list"]) / len(stats["yield_per_list"]) if stats["yield_per_list"] else 0.0
                process_loss = max(0.0, round((stats["melting"] - stats["pouring"]) / 1000.0, 1))
                
                monthly_melting.append({
                    "month": m_label,
                    "melting": round(stats["melting"] / 1000.0, 1),
                    "pouring": round(stats["pouring"] / 1000.0, 1),
                    "ok_wt": round(stats["ok_wt"] / 1000.0, 1),
                    "rej_wt": round(stats["rej_wt"] / 1000.0, 1),
                    "rej_per": round(avg_rej, 2),
                    "unit_per_ton": round(avg_unit, 1),
                    "rr_ton": round(stats["rr_ton"] / 1000.0, 1),
                    "loss": process_loss,
                    "yield_per": round(avg_yield, 2)
                })
        
        return {
            "kpis": {
                "casting_produced_month": casting_produced_month,
                "casting_produced_prev": casting_produced_prev,
                "casting_produced_avg": casting_produced_avg,
                "casting_produced_prev_avg": casting_produced_prev_avg,
                "casting_rej_month": casting_rej_month,
                "casting_rej_prev": casting_rej_prev,
                "casting_rej_percent": casting_rej_percent,
                "casting_rej_prev_percent": casting_rej_prev_percent,
                "pouring": pouring,
                "net_wt": net_wt,
                "rr": rr,
                "yield_percent": yield_percent,
                "unit_consumed_curr": unit_consumed_curr,
                "unit_consumed_prev": unit_consumed_prev
            },
            "daily_production_chart": {
                "labels": daily_labels,
                "values": daily_production
            },
            "top_rejected_chart": {
                "labels": [c["casting_name"] for c in top_rejected],
                "values": [c["wt"] for c in top_rejected]
            },
            "pending_production": pending_production,
            "monthly_melting": monthly_melting
        }

    def _get_inquiry_data(self, start_dt, end_dt):
        crm_exists = 'crm.lead' in self.env
        inquiries_count = 0
        inquiries_value = 0.0
        quotes_count = 0
        quotes_value = 0.0
        orders_count = 0
        conversion_rate = 0.0
        
        if crm_exists:
            leads = self.env['crm.lead'].search([
                ('create_date', '>=', start_dt),
                ('create_date', '<=', end_dt)
            ] if start_dt and end_dt else [])
            inquiries_count = len(leads)
            inquiries_value = round(sum(leads.mapped('expected_revenue')) / 10000000.0, 2) # Cr
            
            quotes = leads.filtered(lambda l: l.probability > 0)
            quotes_count = len(quotes)
            quotes_value = sum(quotes.mapped('expected_revenue'))
            
            won_leads = leads.filtered(lambda l: l.probability == 100)
            orders_count = len(won_leads)
            conversion_rate = round((orders_count / inquiries_count) * 100.0, 2) if inquiries_count > 0 else 0.0
            
        avg_inquiry_value = round(inquiries_value * 100.0 / inquiries_count, 1) if inquiries_count > 0 else 0.0
        regret_rate = 0.0
        
        trend = []
        if crm_exists:
            self.env.cr.execute("""
                SELECT TO_CHAR(create_date, 'Mon YYYY') as m_label, 
                       COUNT(id) as count,
                       COUNT(CASE WHEN probability > 0 THEN 1 END) as quotes_count
                FROM crm_lead
                GROUP BY TO_CHAR(create_date, 'Mon YYYY'), EXTRACT(MONTH FROM create_date), EXTRACT(YEAR FROM create_date)
                ORDER BY EXTRACT(YEAR FROM create_date) ASC, EXTRACT(MONTH FROM create_date) ASC
            """)
            for r in self.env.cr.dictfetchall():
                trend.append({
                    "month": r["m_label"].strip(),
                    "inquiries": r["count"],
                    "quotes": r["quotes_count"] or 0
                })
        
        inquiry_types = {}
        if crm_exists:
            # Group crm.lead by partner country
            self.env.cr.execute("""
                SELECT rc.name as country, SUM(cl.expected_revenue) as val
                FROM crm_lead cl
                JOIN res_partner rp ON cl.partner_id = rp.id
                JOIN res_country rc ON rp.country_id = rc.id
                GROUP BY rc.name
            """)
            for r in self.env.cr.dictfetchall():
                inquiry_types[r["country"]] = float(r["val"] or 0.0)
        
        open_inquiries = []
        if crm_exists:
            open_leads = self.env['crm.lead'].search([('probability', '<', 100)], limit=5)
            for l in open_leads:
                open_inquiries.append({
                    "inquiry_no": l.name or f"LEAD-{l.id}",
                    "date": l.create_date.strftime("%d %b %Y") if l.create_date else "",
                    "quotation_no": "-",
                    "quotation_date": "-",
                    "customer": l.partner_id.name or "Prospect",
                    "item": l.referred or "N/A",
                    "item_code": "-"
                })
        
        inquiry_about = {}
        if crm_exists:
            # Group expected revenue by lead name / topic
            self.env.cr.execute("""
                SELECT name, SUM(expected_revenue) as val
                FROM crm_lead
                GROUP BY name
                LIMIT 6
            """)
            for r in self.env.cr.dictfetchall():
                inquiry_about[r["name"]] = float(r["val"] or 0.0)
        
        return {
            "kpis": {
                "inquiries_count": inquiries_count,
                "inquiries_value": inquiries_value,
                "quotes_count": quotes_count,
                "quotes_value": quotes_value,
                "orders_count": orders_count,
                "conversion_rate": conversion_rate,
                "avg_inquiry_value": avg_inquiry_value,
                "regret_rate": regret_rate
            },
            "trend_chart": {
                "labels": [t["month"] for t in trend],
                "inquiries": [t["inquiries"] for t in trend],
                "quotes": [t["quotes"] for t in trend]
            },
            "inquiry_types_chart": {
                "labels": list(inquiry_types.keys()),
                "values": list(inquiry_types.values())
            },
            "open_inquiries": open_inquiries,
            "inquiry_about_chart": {
                "labels": list(inquiry_about.keys()),
                "values": list(inquiry_about.values())
            }
        }

    def _get_quality_alerts(self, filters=None):
        """
        Scans all 9 chemical, mechanical, and micro analysis line models for out-of-bounds metrics.
        """
        quality_alerts = []
        try:
            start_dt, end_dt = self._get_date_range(filters)
            base_domain = [('state', '=', 'registered')]
            if start_dt and end_dt:
                base_domain.append(('date', '>=', start_dt.date()))
                base_domain.append(('date', '<=', end_dt.date()))
            
            # Fetch separately to ensure we don't crowd out mechanical and micro records
            chem_entries = self.env['casting.production.entry'].search(
                base_domain + [('stage', '=', 'chemical_analysis')],
                order='date desc, id desc', limit=100
            )
            mech_entries = self.env['casting.production.entry'].search(
                base_domain + [('stage', '=', 'mechanical_analysis')],
                order='date desc, id desc', limit=100
            )
            micro_entries = self.env['casting.production.entry'].search(
                base_domain + [('stage', '=', 'micro_analysis')],
                order='date desc, id desc', limit=100
            )
            
            entries = chem_entries + mech_entries + micro_entries
            entry_ids = entries.ids
            if entry_ids:
                models_to_check = [
                    ('Chemical', 'casting.production.chemical.reading.1.line', '1st Chemical'),
                    ('Chemical', 'casting.production.chemical.reading.2.line', '2nd Chemical'),
                    ('Chemical', 'casting.production.chemical.reading.3.line', '3rd Chemical'),
                    ('Mechanical', 'casting.production.mechanical.reading.1.line', '1st Mechanical'),
                    ('Mechanical', 'casting.production.mechanical.reading.2.line', '2nd Mechanical'),
                    ('Mechanical', 'casting.production.mechanical.reading.3.line', '3rd Mechanical'),
                    ('Micro', 'casting.production.micro.reading.1.line', '1st Micro'),
                    ('Micro', 'casting.production.micro.reading.2.line', '2nd Micro'),
                    ('Micro', 'casting.production.micro.reading.3.line', '3rd Micro'),
                ]
                for analysis_type, model_name, label in models_to_check:
                    lines = self.env[model_name].search([('production_id', 'in', entry_ids)])
                    for line in lines:
                        achieved = line.achieved_val
                        minimum = line.min_val
                        maximum = line.max_val
                        
                        is_alert = False
                        status = ""
                        if minimum > 0.0 and achieved < minimum:
                            is_alert = True
                            status = "Too Low"
                        elif maximum > 0.0 and achieved > maximum:
                            is_alert = True
                            status = "Too High"
                            
                        if is_alert:
                            quality_alerts.append({
                                "type": analysis_type,
                                "reading_label": label,
                                "entry_no": line.production_id.name or f"Entry {line.production_id.id}",
                                "heat_no": line.production_id.heat_no_id.name or "N/A",
                                "element": line.element_name or "Unknown",
                                "min": round(minimum, 3),
                                "max": round(maximum, 3),
                                "achieved": round(achieved, 3),
                                "status": status,
                                "date": line.production_id.date.strftime("%Y-%m-%d") if line.production_id.date else ""
                            })
        except Exception:
            pass
        return quality_alerts

    @api.model
    def get_ai_insights(self, filters=None):
        """
        Retrieves Groq API key and feeds metrics to Groq LLM to generate predictive insights.
        """
        import requests
        import json

        quality_alerts = self._get_quality_alerts(filters)

        debug_counts = {
            "chem_total": self.env['casting.production.entry'].search_count([('stage', '=', 'chemical_analysis')]),
            "chem_reg": self.env['casting.production.entry'].search_count([('stage', '=', 'chemical_analysis'), ('state', '=', 'registered')]),
            "mech_total": self.env['casting.production.entry'].search_count([('stage', '=', 'mechanical_analysis')]),
            "mech_reg": self.env['casting.production.entry'].search_count([('stage', '=', 'mechanical_analysis'), ('state', '=', 'registered')]),
            "micro_total": self.env['casting.production.entry'].search_count([('stage', '=', 'micro_analysis')]),
            "micro_reg": self.env['casting.production.entry'].search_count([('stage', '=', 'micro_analysis'), ('state', '=', 'registered')]),
            "mech_lines_1_count": self.env['casting.production.mechanical.reading.1.line'].search_count([]),
            "micro_lines_1_count": self.env['casting.production.micro.reading.1.line'].search_count([]),
        }

        api_key = self.env['ir.config_parameter'].sudo().get_param('casting_management.groq_api_key')
        if not api_key:
            return {
                "error": "API_KEY_MISSING",
                "message": "Groq API Key is missing. Please configure it in mCast Settings.",
                "quality_alerts": quality_alerts,
                "debug_counts": debug_counts
            }

        # 1. Gather context data
        data_summary = {}
        try:
            dashboard_data = self.get_dashboard_data(filters)
            exec_kpis = dashboard_data.get("executive_dashboard", {}).get("kpis", {})
            sales_kpis = dashboard_data.get("sales_dashboard", {}).get("kpis", {})
            purchase_kpis = dashboard_data.get("purchase_dashboard", {}).get("kpis", {})
            production_kpis = dashboard_data.get("production_dashboard", {}).get("kpis", {})
            inquiry_kpis = dashboard_data.get("inquiry_dashboard", {}).get("kpis", {})
            
            late_suppliers = dashboard_data.get("purchase_dashboard", {}).get("late_suppliers", [])
            stock_out = dashboard_data.get("purchase_dashboard", {}).get("stock_out", [])
            pending_production = dashboard_data.get("production_dashboard", {}).get("pending_production", [])
            
            data_summary = {
                "time_period": filters.get("time_filter", "this_month") if filters else "this_month",
                "current_sales_rs": exec_kpis.get("month_sales", 0.0),
                "current_purchase_rs": exec_kpis.get("month_purchase", 0.0),
                "current_production_tons": exec_kpis.get("month_production", 0.0),
                "current_rejection_tons": exec_kpis.get("month_rejection", 0.0),
                "inquiries_received": inquiry_kpis.get("inquiries_count", 0),
                "inquiries_conversion_rate": inquiry_kpis.get("conversion_rate", 0.0),
                "sales_achieved_goal_percent": sales_kpis.get("achieved_goal", 0.0),
                "rejection_percent": production_kpis.get("casting_rej_percent", 0.0),
                "yield_percent": production_kpis.get("yield_percent", 0.0),
                "late_suppliers": [{"name": s.get("supplier_name"), "late_count": s.get("late_count")} for s in late_suppliers[:3]],
                "stock_out_items_count": len(stock_out),
                "pending_production_items_count": len(pending_production),
                "quality_deviations_count": len(quality_alerts),
                "quality_deviations": quality_alerts[:15]
            }
        except Exception as e:
            data_summary = {"error": f"Failed to aggregate statistics: {str(e)}"}

        # 2. Call Groq API
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        system_prompt = """You are a senior casting foundry business consultant and predictive analytics AI.
Your job is to analyze the provided foundry operations data and generate a JSON object with:
1. "summary": A detailed executive forecast summary and trends overview in markdown. Mention the specific metrics and evaluate sales, production, rejections, and inventory. Mention any specific quality analysis element deviations if present in the data.
2. "predicted_kpis":
   - "sales_next_month": predicted sales in INR (float)
   - "production_next_month": predicted production in tons (float)
   - "rejection_rate_next_month": predicted rejection rate percentage (float)
   - "material_demand_forecast": predicted raw material purchase demand in INR (float)
3. "recommendations": A list of dicts with keys "title", "description", "priority" ("Critical"|"Warning"|"Opportunity"), and "impact". Provide exactly 3 actionable foundry suggestions.
4. "anomalies": A list of dicts with keys "title", "description", "mitigation". Provide exactly 2 operation risks or inventory bottlenecks.
5. "predicted_charts": A dict with keys "labels" (list of next 3 month names, e.g. ["Aug", "Sep", "Oct"]), "predicted_sales" (list of 3 floats, each representing a forecast of sales in lacs/100,000s), and "predicted_production" (list of 3 floats, representing production in tons).

Return ONLY a valid JSON object matching this schema. Do not write any HTML, markdown block wraps (like ```json), or preamble."""

        user_prompt = f"Here is the foundry operation data summary: {json.dumps(data_summary)}"

        initial_model = self.env['casting.groq.ai.service']._get_groq_model()
        candidates = [initial_model, "openai/gpt-oss-120b", "openai/gpt-oss-20b", "groq/compound", "groq/compound-mini"]
        models_to_try = []
        for m in candidates:
            if m and m not in models_to_try:
                models_to_try.append(m)

        last_res = None
        for target_model in models_to_try:
            payload = {
                "model": target_model,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0.2
            }

            try:
                res = requests.post(url, headers=headers, json=payload, timeout=20)
                last_res = res
                if res.status_code == 200:
                    result_json = res.json()
                    content = result_json['choices'][0]['message']['content']
                    result_data = json.loads(content)
                    result_data["quality_alerts"] = quality_alerts
                    result_data["debug_counts"] = debug_counts
                    self.env['ir.config_parameter'].sudo().set_param('casting_management.groq_model', target_model)
                    return result_data
                elif res.status_code == 404 and "model_not_found" in res.text:
                    continue
                else:
                    break
            except Exception as e:
                return {
                    "error": "CONNECTION_FAILED",
                    "message": f"Failed to contact Groq API or parse response: {str(e)}",
                    "quality_alerts": quality_alerts,
                    "debug_counts": debug_counts
                }

        return {
            "error": "GROQ_API_ERROR",
            "message": f"Groq API returned status {last_res.status_code if last_res else 400}: {last_res.text if last_res else 'Unknown error'}",
            "quality_alerts": quality_alerts,
            "debug_counts": debug_counts
        }

    @api.model
    def ask_ai_question(self, question, filters=None):
        """
        Allows users to ask dynamic questions about the casting operations dataset.
        """
        import requests
        import json

        api_key = self.env['ir.config_parameter'].sudo().get_param('casting_management.groq_api_key')
        if not api_key:
            return {
                "error": "API_KEY_MISSING",
                "message": "Groq API Key is missing. Please configure it in mCast Settings."
            }

        # Gather context data
        data_summary = {}
        try:
            dashboard_data = self.get_dashboard_data(filters)
            exec_kpis = dashboard_data.get("executive_dashboard", {}).get("kpis", {})
            sales_kpis = dashboard_data.get("sales_dashboard", {}).get("kpis", {})
            purchase_kpis = dashboard_data.get("purchase_dashboard", {}).get("kpis", {})
            production_kpis = dashboard_data.get("production_dashboard", {}).get("kpis", {})
            inquiry_kpis = dashboard_data.get("inquiry_dashboard", {}).get("kpis", {})
            
            data_summary = {
                "sales_month": exec_kpis.get("month_sales", 0.0),
                "purchase_month": exec_kpis.get("month_purchase", 0.0),
                "production_month_tons": exec_kpis.get("month_production", 0.0),
                "rejection_month_tons": exec_kpis.get("month_rejection", 0.0),
                "rejection_percent": production_kpis.get("casting_rej_percent", 0.0),
                "inquiries_count": inquiry_kpis.get("inquiries_count", 0),
                "conversion_rate": inquiry_kpis.get("conversion_rate", 0.0),
                "pending_pos": purchase_kpis.get("pending_po", 0),
                "rm_inventory_lacs": purchase_kpis.get("rm_inventory", 0.0)
            }
        except Exception:
            pass

        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        system_prompt = f"""You are a helpful AI assistant for a Casting Foundry (mCast).
Answer the user's question directly, clearly and concisely.
Use the following current operations summary as reference context where appropriate:
{json.dumps(data_summary)}

Keep your answer under 150 words and use bullet points or brief markdown formatting where helpful."""

        initial_model = self.env['casting.groq.ai.service']._get_groq_model()
        candidates = [initial_model, "openai/gpt-oss-120b", "openai/gpt-oss-20b", "groq/compound", "groq/compound-mini"]
        models_to_try = []
        for m in candidates:
            if m and m not in models_to_try:
                models_to_try.append(m)

        last_res = None
        for target_model in models_to_try:
            payload = {
                "model": target_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question}
                ],
                "temperature": 0.4
            }

            try:
                res = requests.post(url, headers=headers, json=payload, timeout=20)
                last_res = res
                if res.status_code == 200:
                    result_json = res.json()
                    content = result_json['choices'][0]['message']['content']
                    self.env['ir.config_parameter'].sudo().set_param('casting_management.groq_model', target_model)
                    return {"answer": content}
                elif res.status_code == 404 and "model_not_found" in res.text:
                    continue
                else:
                    break
            except Exception as e:
                return {"error": "CONNECTION_FAILED", "message": str(e)}

        return {"error": "GROQ_API_ERROR", "message": f"Groq API returned {last_res.status_code if last_res else 400}"}
