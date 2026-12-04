/** @odoo-module **/

import { Component, onMounted, onWillUnmount, useState, xml, useRef, onWillStart, markup } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { loadBundle } from "@web/core/assets";


class CastingDashboard extends Component {
    static props = ["*"];
    static template = xml`
        <div class="o_casting_dashboard_container">
            <!-- Filter Bar / Header -->
            <header class="o_casting_dashboard_header d-flex flex-wrap align-items-center justify-content-between p-4 gap-3">
                <div class="d-flex align-items-center gap-3">
                    <div class="o_casting_logo_wrapper">
                        <img src="/casting_management/static/src/img/mcast_logo.jpg" alt="mCast Logo" class="o_casting_logo_img"/>
                    </div>
                    <div>
                        <h1 class="o_casting_dashboard_title m-0">mCast Analytics</h1>
                        <p class="o_casting_dashboard_subtitle m-0">Dynamic Multi-Dashboard Control Center</p>
                    </div>
                    
                    <!-- Dashboard Prev/Next & Selector Dropdown -->
                    <div class="d-flex align-items-center gap-2 ms-4 o_dashboard_navigator">
                        <select class="form-select o_dashboard_select" t-model="state.active_dashboard" t-on-change="onDashboardSelect" t-att-disabled="state.loading" style="border-radius: 10px; font-weight: 600; height: 38px; width: 230px; cursor: pointer;">
                            <option value="1">1. Purchase Analytics</option>
                            <option value="2">2. Sales Analytics</option>
                            <option value="3">3. Inquiry Analytics</option>
                            <option value="4">4. Overall Executive Overview</option>
                            <option value="5">5. Production &amp; Melting</option>
                            <option value="6">6. AI Predictive Insights</option>
                        </select>
                    </div>
                </div>

                <!-- Filters Control Group -->
                <div class="o_casting_filters_panel d-flex flex-wrap gap-2 align-items-center">
                    <!-- Quick Presets -->
                    <div class="o_filter_group">
                        <label class="o_filter_label"><i class="fa fa-calendar-check-o me-1"/>Period</label>
                        <select class="form-select o_filter_select" t-model="state.filters.time_filter" t-on-change="onFilterChange">
                            <option value="today">Today</option>
                            <option value="yesterday">Yesterday</option>
                            <option value="this_week">This Week</option>
                            <option value="last_week">Last Week</option>
                            <option value="this_month">This Month</option>
                            <option value="last_month">Last Month</option>
                            <option value="this_year">This Year</option>
                            <option value="last_year">Last Year</option>
                            <option value="custom">Custom Range</option>
                        </select>
                    </div>

                    <!-- Custom Date Picker Fields -->
                    <t t-if="state.filters.time_filter === 'custom'">
                        <div class="o_filter_group">
                            <label class="o_filter_label">Start</label>
                            <input type="date" class="form-control o_filter_input" t-model="state.filters.start_date"/>
                        </div>
                        <div class="o_filter_group">
                            <label class="o_filter_label">End</label>
                            <input type="date" class="form-control o_filter_input" t-model="state.filters.end_date"/>
                        </div>
                    </t>

                    <div class="o_filter_group">
                        <label class="o_filter_label"><i class="fa fa-history me-1"/>Year</label>
                        <select class="form-select o_filter_select" t-model="state.filters.year" t-on-change="onFilterChange">
                            <option value="all">All Years</option>
                            <t t-foreach="state.data.filters?.years || []" t-as="yr" t-key="yr">
                                <option t-att-value="yr"><t t-esc="yr"/></option>
                            </t>
                        </select>
                    </div>

                    <div class="o_filter_group">
                        <label class="o_filter_label">Month</label>
                        <select class="form-select o_filter_select" t-model="state.filters.month" t-on-change="onFilterChange" t-att-disabled="state.filters.year === 'all'">
                            <option value="all">All Months</option>
                            <t t-foreach="state.data.filters?.months || []" t-as="m" t-key="m.value">
                                <option t-att-value="m.value"><t t-esc="m.name"/></option>
                            </t>
                        </select>
                    </div>

                    <!-- Action Buttons -->
                    <div class="d-flex gap-2 align-self-end">
                        <button class="btn btn-primary o_btn_apply" t-on-click="applyFilters" t-att-disabled="state.loading" style="height: 38px; border-radius: 10px; font-weight: 600;">
                            <i class="fa fa-filter me-1"/>Apply Filter
                        </button>
                        <button class="btn btn-secondary o_btn_clear" t-on-click="clearFilters" t-att-disabled="state.loading" style="height: 38px; border-radius: 10px; font-weight: 600;">
                            <i class="fa fa-times-circle me-1"/>Clear Filter
                        </button>
                    </div>
                </div>
            </header>

            <!-- Dashboard Content Scrollable Area -->
            <main class="o_casting_dashboard_body p-4" style="flex: 1; overflow-y: auto;">
                
                <t t-if="state.loading">
                    <div class="o_casting_loader_container d-flex flex-column align-items-center justify-content-center py-5">
                        <div class="spinner-border text-primary" role="status">
                            <span class="visually-hidden">Loading...</span>
                        </div>
                        <p class="mt-3 text-muted">Calculating mCast Analytics...</p>
                    </div>
                </t>

                <t t-else="">
                    <!-- ─── 1. PURCHASE ANALYTICS DASHBOARD ─── -->
                    <t t-if="state.active_dashboard === 1">
                        <div class="row g-4 mb-4">
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-sales" t-on-click="() => this.openModelList('purchase.order')">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-shopping-cart"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Purchase (in lacs)</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.purchase_dashboard?.kpis?.purchase_lacs || 0"/> L</h3>
                                        <div class="o_kpi_sub">Daily Avg: <t t-esc="state.data.purchase_dashboard?.kpis?.daily_avg || 0"/></div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-purchase">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-arrow-circle-down"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Inward (in lacs)</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.purchase_dashboard?.kpis?.inward_curr || 0"/> L</h3>
                                        <div class="o_kpi_sub">Prev: <t t-esc="state.data.purchase_dashboard?.kpis?.inward_prev || 0"/> L | Avg: <t t-esc="state.data.purchase_dashboard?.kpis?.inward_avg || 0"/></div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-mfg">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-database"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Raw Material Inventory</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.purchase_dashboard?.kpis?.rm_inventory || 0"/> L</h3>
                                        <div class="o_kpi_sub">Live value in lacs</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-red">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-exclamation-triangle"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Pending POs / Indents</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.purchase_dashboard?.kpis?.pending_po || 0"/></h3>
                                        <div class="o_kpi_sub">POs to be approved</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                        </div>

                        <div class="row g-4 mb-4">
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card h-100">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-pie-chart me-2"/>Item Group Wise Purchase (in lacs)</h4>
                                    <div class="chart-container" style="position: relative; height: 300px;">
                                        <canvas t-ref="purchaseItemGroupsChart"/>
                                    </div>
                                </div>
                            </div>
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card h-100">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-clock-o me-2"/>Top 5 Late Delivery Supplier</h4>
                                    <div class="table-responsive">
                                        <table class="table o_ranking_table m-0">
                                            <thead>
                                                <tr>
                                                    <th>Supplier Name</th>
                                                    <th class="text-end">No Of Time Late</th>
                                                    <th class="text-end">Avg Late By(Days)</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr t-foreach="state.data.purchase_dashboard?.late_suppliers || []" t-as="sup" t-key="sup.supplier_name">
                                                    <td class="font-weight-bold text-dark"><t t-esc="sup.supplier_name"/></td>
                                                    <td class="text-end text-danger font-weight-bold"><t t-esc="sup.late_count"/></td>
                                                    <td class="text-end font-weight-bold"><t t-esc="sup.avg_days"/> days</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div class="row g-4">
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-list me-2"/>PO Followup List</h4>
                                    <div class="table-responsive">
                                        <table class="table o_ranking_table m-0">
                                            <thead>
                                                <tr>
                                                    <th>SrNo</th>
                                                    <th>Supplier Name</th>
                                                    <th>PONo</th>
                                                    <th>PODate</th>
                                                    <th>Delivery Date</th>
                                                    <th>Item Code</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr t-foreach="state.data.purchase_dashboard?.po_followup || []" t-as="po" t-key="po.sr_no">
                                                    <td><t t-esc="po.sr_no"/></td>
                                                    <td class="font-weight-bold"><t t-esc="po.supplier_name"/></td>
                                                    <td class="text-primary font-weight-bold"><t t-esc="po.po_no"/></td>
                                                    <td><t t-esc="po.po_date"/></td>
                                                    <td class="text-danger font-weight-bold"><t t-esc="po.delivery_date"/></td>
                                                    <td><span class="badge bg-secondary"><t t-esc="po.item_code"/></span></td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-cubes me-2"/>Stock Out Items</h4>
                                    <div class="table-responsive">
                                        <table class="table o_ranking_table m-0">
                                            <thead>
                                                <tr>
                                                    <th>Item Name</th>
                                                    <th>Item Code</th>
                                                    <th>UOM</th>
                                                    <th class="text-end">Stock</th>
                                                    <th class="text-end">Safety Stock</th>
                                                    <th class="text-end">PendingPOQty</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr t-foreach="state.data.purchase_dashboard?.stock_out || []" t-as="item" t-key="item.item_code">
                                                    <td class="font-weight-bold"><t t-esc="item.item_name"/></td>
                                                    <td><t t-esc="item.item_code"/></td>
                                                    <td><t t-esc="item.uom"/></td>
                                                    <td class="text-end text-danger font-weight-bold"><t t-esc="item.stock"/></td>
                                                    <td class="text-end font-weight-bold"><t t-esc="item.safety_stock"/></td>
                                                    <td class="text-end text-success font-weight-bold"><t t-esc="item.pending_po"/></td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </t>

                    <!-- ─── 2. SALES ANALYTICS DASHBOARD ─── -->
                    <t t-if="state.active_dashboard === 2">
                        <div class="row g-4 mb-4">
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-sales" t-on-click="() => this.openModelList('sale.order')">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-cube"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Casting Sold (Wt in ton)</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.sales_dashboard?.kpis?.curr_sold_wt || 0"/> t</h3>
                                        <div class="o_kpi_sub">Prev Month: <t t-esc="state.data.sales_dashboard?.kpis?.prev_sold_wt || 0"/> t | Avg: <t t-esc="state.data.sales_dashboard?.kpis?.avg_sold_wt || 0"/></div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-purchase">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-line-chart"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Turn Over (in lacs)</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.sales_dashboard?.kpis?.curr_turnover || 0"/> L</h3>
                                        <div class="o_kpi_sub">Prev Month: <t t-esc="state.data.sales_dashboard?.kpis?.prev_turnover || 0"/> L</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-mfg">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-reply-all"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Casting Return (in ton)</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.sales_dashboard?.kpis?.return_month || 0"/> t</h3>
                                        <div class="o_kpi_sub">Year: <t t-esc="state.data.sales_dashboard?.kpis?.return_year || 0"/> t (<t t-esc="state.data.sales_dashboard?.kpis?.return_year_qty || 0"/> Qty)</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-red">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-hourglass-half"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Pending Orders (ton)</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.sales_dashboard?.kpis?.pending_orders_ton || 0"/> t</h3>
                                        <div class="o_kpi_sub">Achieved Goal: <t t-esc="state.data.sales_dashboard?.kpis?.achieved_goal || 0"/>%</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                        </div>

                        <div class="row g-4 mb-4">
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card h-100">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-bar-chart me-2"/>Top 10 Sales Items (in lacs)</h4>
                                    <div class="chart-container" style="position: relative; height: 320px;">
                                        <canvas t-ref="salesTopItemsChart"/>
                                    </div>
                                </div>
                            </div>
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card h-100">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-pie-chart me-2"/>Customer Ind Type Wise Sales</h4>
                                    <div class="chart-container" style="position: relative; height: 320px;">
                                        <canvas t-ref="salesCustomerTypesChart"/>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div class="row g-4">
                            <div class="col-12">
                                <div class="o_dashboard_section_card">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-area-chart me-2"/>Daily Sales Current Month Vs Last Month (in lacs)</h4>
                                    <div class="chart-container" style="position: relative; height: 280px;">
                                        <canvas t-ref="salesDailyComparisonChart"/>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </t>

                    <!-- ─── 3. INQUIRY ANALYTICS DASHBOARD ─── -->
                    <t t-if="state.active_dashboard === 3">
                        <div class="row g-4 mb-4">
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-sales" t-on-click="() => this.openModelList('crm.lead')">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-phone"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Inquiries Received</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.inquiry_dashboard?.kpis?.inquiries_count || 0"/></h3>
                                        <div class="o_kpi_sub">Value: <t t-esc="state.data.inquiry_dashboard?.kpis?.inquiries_value || 0"/> Cr</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-purchase">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-file-text-o"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Quote Sent</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.inquiry_dashboard?.kpis?.quotes_count || 0"/></h3>
                                        <div class="o_kpi_sub">Value: <t t-esc="state.data.inquiry_dashboard?.kpis?.quotes_value || 0"/> Rs</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-mfg">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-check-square-o"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Orders Received</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.inquiry_dashboard?.kpis?.orders_count || 0"/></h3>
                                        <div class="o_kpi_sub">Conversion: <t t-esc="state.data.inquiry_dashboard?.kpis?.conversion_rate || 0"/>%</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-red">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-calculator"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Avg Inquiry Value</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.inquiry_dashboard?.kpis?.avg_inquiry_value || 0"/> L</h3>
                                        <div class="o_kpi_sub">Regret Rate: <t t-esc="state.data.inquiry_dashboard?.kpis?.regret_rate || 0"/>%</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                        </div>

                        <div class="row g-4 mb-4">
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card h-100">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-line-chart me-2"/>Inquiry Quote Trend</h4>
                                    <div class="chart-container" style="position: relative; height: 300px;">
                                        <canvas t-ref="inquiryTrendChart"/>
                                    </div>
                                </div>
                            </div>
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card h-100">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-pie-chart me-2"/>Inquiry Type Breakdown</h4>
                                    <div class="chart-container" style="position: relative; height: 300px;">
                                        <canvas t-ref="inquiryTypesChart"/>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div class="row g-4">
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-folder-open-o me-2"/>Open Inquiries</h4>
                                    <div class="table-responsive">
                                        <table class="table o_ranking_table m-0">
                                            <thead>
                                                <tr>
                                                    <th>Inquiry No</th>
                                                    <th>Date</th>
                                                    <th>QuotationNo</th>
                                                    <th>Customer</th>
                                                    <th>Item Name</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr t-foreach="state.data.inquiry_dashboard?.open_inquiries || []" t-as="inq" t-key="inq.inquiry_no">
                                                    <td class="text-primary font-weight-bold"><t t-esc="inq.inquiry_no"/></td>
                                                    <td><t t-esc="inq.date"/></td>
                                                    <td><t t-esc="inq.quotation_no"/></td>
                                                    <td class="font-weight-bold"><t t-esc="inq.customer"/></td>
                                                    <td class="text-dark font-weight-bold"><t t-esc="inq.item"/></td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-info-circle me-2"/>Inquiry About (in lacs)</h4>
                                    <div class="chart-container" style="position: relative; height: 300px;">
                                        <canvas t-ref="inquiryAboutChart"/>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </t>

                    <!-- ─── 4. OVERALL EXECUTIVE OVERVIEW ─── -->
                    <t t-if="state.active_dashboard === 4">
                        <div class="row g-4 mb-4">
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-sales" t-on-click="() => this.openModelList('sale.order')">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-line-chart"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Sales (<t t-esc="state.data.executive_dashboard?.kpis?.period_label || 'Period'"/>)</span>
                                        <h3 class="o_kpi_value"><t t-esc="formatCurrency(state.data.executive_dashboard?.kpis?.month_sales || 0)"/></h3>
                                        <div class="o_kpi_sub">Yesterday: <t t-esc="formatCurrency(state.data.executive_dashboard?.kpis?.yesterday_sales || 0)"/></div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-purchase" t-on-click="() => this.openModelList('purchase.order')">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-shopping-cart"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Purchase (<t t-esc="state.data.executive_dashboard?.kpis?.period_label || 'Period'"/>)</span>
                                        <h3 class="o_kpi_value"><t t-esc="formatCurrency(state.data.executive_dashboard?.kpis?.month_purchase || 0)"/></h3>
                                        <div class="o_kpi_sub">Yesterday: <t t-esc="formatCurrency(state.data.executive_dashboard?.kpis?.yesterday_purchase || 0)"/></div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-mfg" t-on-click="() => this.openModelList('casting.production.entry')">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-cogs"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Production (<t t-esc="state.data.executive_dashboard?.kpis?.period_label || 'Period'"/>)</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.executive_dashboard?.kpis?.month_production || 0"/> t</h3>
                                        <div class="o_kpi_sub">Yesterday: <t t-esc="state.data.executive_dashboard?.kpis?.yesterday_production || 0"/> t | Year: <t t-esc="state.data.executive_dashboard?.kpis?.year_production || 0"/> t</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-red" t-on-click="() => this.openModelList('casting.production.entry')">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-trash"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Rejection (<t t-esc="state.data.executive_dashboard?.kpis?.period_label || 'Period'"/>)</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.executive_dashboard?.kpis?.month_rejection || 0"/> t</h3>
                                        <div class="o_kpi_sub">Yesterday: <t t-esc="state.data.executive_dashboard?.kpis?.yesterday_rejection || 0"/> t | Year: <t t-esc="state.data.executive_dashboard?.kpis?.year_rejection || 0"/> t</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                        </div>

                        <div class="row g-4 mb-4">
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card h-100">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-bar-chart me-2"/>Daily Sales Chart (in lacs)</h4>
                                    <div class="chart-container" style="position: relative; height: 320px;">
                                        <canvas t-ref="execDailySalesChart"/>
                                    </div>
                                </div>
                            </div>
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card h-100">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-table me-2"/>Month Wise Production Detail</h4>
                                    <div class="table-responsive">
                                        <table class="table o_ranking_table m-0" style="font-size: 13px;">
                                            <thead>
                                                <tr>
                                                    <th>Months</th>
                                                    <th>Production Qty</th>
                                                    <th>Production Weight</th>
                                                    <th>Rej Qty</th>
                                                    <th>Rej Weight</th>
                                                    <th>Dispatch Qty</th>
                                                    <th>Dispatch Wt</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr t-foreach="state.data.executive_dashboard?.production_detail_table || []" t-as="row" t-key="row.month">
                                                    <td class="font-weight-bold text-dark"><t t-esc="row.month"/></td>
                                                    <td><t t-esc="row.prod_qty"/></td>
                                                    <td class="font-weight-bold text-success"><t t-esc="row.prod_wt"/> kg</td>
                                                    <td><t t-esc="row.rej_qty"/></td>
                                                    <td class="text-danger"><t t-esc="row.rej_wt"/> kg</td>
                                                    <td><t t-esc="row.dispatch_qty"/></td>
                                                    <td class="font-weight-bold text-info"><t t-esc="row.dispatch_wt"/> kg</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div class="row g-4">
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-pie-chart me-2"/>Top 10 Rejection By Reason (% wise)</h4>
                                    <div class="chart-container" style="position: relative; height: 320px;">
                                        <t t-if="state.data.executive_dashboard?.rejection_reasons_chart?.values?.length &gt; 0">
                                            <canvas t-ref="execRejectionReasonsChart"/>
                                        </t>
                                        <t t-else="">
                                            <div class="d-flex align-items-center justify-content-center text-muted h-100" style="min-height: 250px;">
                                                <div class="text-center">
                                                    <i class="fa fa-info-circle fa-2x mb-2 opacity-50"/>
                                                    <p class="mb-0">No rejection reasons recorded for this period</p>
                                                </div>
                                            </div>
                                        </t>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </t>

                    <!-- ─── 5. PRODUCTION & MELTING ANALYTICS ─── -->
                    <t t-if="state.active_dashboard === 5">
                        <div class="row g-4 mb-4">
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-sales" t-on-click="() => this.openModelList('casting.production.entry')">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-industry"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Casting Produced</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.production_dashboard?.kpis?.casting_produced_month || 0"/> t</h3>
                                        <div class="o_kpi_sub">Prev Month: <t t-esc="state.data.production_dashboard?.kpis?.casting_produced_prev || 0"/> t | Avg: <t t-esc="state.data.production_dashboard?.kpis?.casting_produced_avg || 0"/></div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-purchase">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-times-circle"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Casting Rejection</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.production_dashboard?.kpis?.casting_rej_month || 0"/> t</h3>
                                        <div class="o_kpi_sub">Rej %: <t t-esc="state.data.production_dashboard?.kpis?.casting_rej_percent || 0"/>% (Prev: <t t-esc="state.data.production_dashboard?.kpis?.casting_rej_prev_percent || 0"/>%)</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-mfg">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-fire"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Melting Yield Details</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.production_dashboard?.kpis?.yield_percent || 0"/> %</h3>
                                        <div class="o_kpi_sub">Pouring: <t t-esc="state.data.production_dashboard?.kpis?.pouring || 0"/> t | Net Wt: <t t-esc="state.data.production_dashboard?.kpis?.net_wt || 0"/> t</div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                            <div class="col-12 col-md-6 col-lg-3">
                                <div class="o_kpi_card gradient-red">
                                    <div class="o_kpi_icon_wrap"><i class="fa fa-bolt"/></div>
                                    <div class="o_kpi_content">
                                        <span class="o_kpi_label">Total Unit Consumed</span>
                                        <h3 class="o_kpi_value"><t t-esc="state.data.production_dashboard?.kpis?.unit_consumed_curr || 0"/></h3>
                                        <div class="o_kpi_sub">Prev Month: <t t-esc="state.data.production_dashboard?.kpis?.unit_consumed_prev || 0"/></div>
                                    </div>
                                    <div class="o_kpi_glow"/>
                                </div>
                            </div>
                        </div>

                        <div class="row g-4 mb-4">
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card h-100">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-bar-chart me-2"/>Daily Production Of Current Month</h4>
                                    <div class="chart-container" style="position: relative; height: 320px;">
                                        <canvas t-ref="prodDailyChart"/>
                                    </div>
                                </div>
                            </div>
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card h-100">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-bar-chart me-2"/>Top 10 Rejected Casting (in kg)</h4>
                                    <div class="chart-container" style="position: relative; height: 320px;">
                                        <canvas t-ref="prodTopRejectedChart"/>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div class="row g-4">
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-hourglass-start me-2"/>Pending Production Against Schedule/Order</h4>
                                    <div class="table-responsive">
                                        <table class="table o_ranking_table m-0">
                                            <thead>
                                                <tr>
                                                    <th>Casting Name</th>
                                                    <th>Casting Code</th>
                                                    <th class="text-end">Pending Qty</th>
                                                    <th class="text-end">Pending Weight</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr t-foreach="state.data.production_dashboard?.pending_production || []" t-as="row" t-key="row.casting_code">
                                                    <td class="font-weight-bold text-dark"><t t-esc="row.casting_name"/></td>
                                                    <td><span class="badge bg-info"><t t-esc="row.casting_code"/></span></td>
                                                    <td class="text-end font-weight-bold"><t t-esc="row.pending_qty"/></td>
                                                    <td class="text-end text-warning font-weight-bold"><t t-esc="row.pending_wt"/> ton</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                            <div class="col-12 col-xl-6">
                                <div class="o_dashboard_section_card">
                                    <h4 class="o_section_title mb-3"><i class="fa fa-flask me-2"/>Monthly Melting Summary</h4>
                                    <div class="table-responsive">
                                        <table class="table o_ranking_table m-0" style="font-size: 12px;">
                                            <thead>
                                                <tr>
                                                    <th>Month</th>
                                                    <th>Melting(t)</th>
                                                    <th>Pouring(t)</th>
                                                    <th>OK Wt(t)</th>
                                                    <th>Rej Wt(t)</th>
                                                    <th>Rej%</th>
                                                    <th>Yield%</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                <tr t-foreach="state.data.production_dashboard?.monthly_melting || []" t-as="row" t-key="row.month">
                                                    <td class="font-weight-bold text-dark"><t t-esc="row.month"/></td>
                                                    <td><t t-esc="row.melting"/></td>
                                                    <td><t t-esc="row.pouring"/></td>
                                                    <td class="font-weight-bold text-success"><t t-esc="row.ok_wt"/></td>
                                                    <td class="text-danger"><t t-esc="row.rej_wt"/></td>
                                                    <td class="text-danger font-weight-bold"><t t-esc="row.rej_per"/>%</td>
                                                    <td class="text-info font-weight-bold"><t t-esc="row.yield_per"/>%</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </t>
                    
                    <!-- ─── 6. AI PREDICTIVE INSIGHTS ─── -->
                    <t t-if="state.active_dashboard === 6">
                        <t t-if="state.aiData?.error === 'API_KEY_MISSING'">
                            <div class="o_dashboard_section_card text-center p-5 rounded-4 border" style="background-color: #ffffff;">
                                <div class="mb-4 mt-3">
                                    <i class="fa fa-key text-warning" style="font-size: 64px;"/>
                                </div>
                                <h3 class="font-weight-bold text-dark">Groq API Key Required</h3>
                                <p class="text-muted mx-auto" style="max-width: 500px; font-size: 14px;">
                                    To unlock AI-powered predictive analytics, forecasts, risk mitigations, and natural language questions, please configure a valid Groq API Key in your configuration settings.
                                </p>
                                <button class="btn btn-primary mt-3 mb-3" t-on-click="goToSettings" style="border-radius: 10px; font-weight: 600; padding: 10px 24px;">
                                    <i class="fa fa-cogs me-2"/>Go to Settings
                                </button>
                            </div>
                        </t>
                        <t t-elif="state.aiData?.error">
                            <div class="alert alert-danger p-4 text-center rounded-4">
                                <i class="fa fa-exclamation-triangle me-2" style="font-size: 32px;"/>
                                <h4 class="alert-heading font-weight-bold mt-2">AI Copilot Error</h4>
                                <p class="mb-3"><t t-esc="state.aiData.message || 'An error occurred while contacting the AI service.'" /></p>
                                <button class="btn btn-outline-danger" t-on-click="generateAIInsights">
                                    <i class="fa fa-refresh me-2"/>Try Again
                                </button>
                            </div>
                        </t>
                        <t t-else="">
                            <!-- AI Status banner & Trigger button -->
                            <div class="d-flex align-items-center justify-content-between p-3 mb-4 rounded-4" style="background: linear-gradient(135deg, #1e1b4b, #311042); border: 1px solid #4338ca; box-shadow: 0 4px 20px rgba(99, 102, 241, 0.15);">
                                <div class="d-flex align-items-center gap-3 text-white">
                                    <div class="ai-pulse-badge position-relative d-flex align-items-center justify-content-center" style="width: 42px; height: 42px; background: rgba(99, 102, 241, 0.2); border-radius: 50%; border: 1px solid #6366f1;">
                                        <span class="position-absolute" style="width: 10px; height: 10px; background-color: #10b981; border-radius: 50%; top: 2px; right: 2px; animation: pulse 2s infinite;"></span>
                                        <i class="fa fa-magic text-white" style="font-size: 18px;"/>
                                    </div>
                                    <div>
                                        <h5 class="m-0 font-weight-bold text-white">mCast AI Copilot Insights</h5>
                                        <p class="m-0 text-white-50" style="font-size: 11px;">Active via Groq Llama 3.3 70B</p>
                                    </div>
                                </div>
                                <button class="btn text-white font-weight-bold d-flex align-items-center gap-2" 
                                        t-on-click="generateAIInsights" t-att-disabled="state.aiLoading"
                                        style="background: linear-gradient(90deg, #6366f1, #a855f7); border: none; border-radius: 10px; padding: 8px 18px; box-shadow: 0 4px 12px rgba(168, 85, 247, 0.3); transition: all 0.2s;">
                                    <t t-if="state.aiLoading">
                                        <span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>
                                        Analyzing operations...
                                    </t>
                                    <t t-else="">
                                        <i class="fa fa-refresh"/>
                                        Re-Generate Insights
                                    </t>
                                </button>
                            </div>

                            <!-- Predictions KPIs -->
                            <div class="row g-4 mb-4">
                                <div class="col-12 col-md-6 col-lg-3">
                                    <div class="o_kpi_card gradient-sales" style="cursor: default;">
                                        <div class="o_kpi_icon_wrap" style="background: rgba(255,255,255,0.2);"><i class="fa fa-line-chart"/></div>
                                        <div class="o_kpi_content">
                                            <span class="o_kpi_label">Forecasted Sales (Next Month)</span>
                                            <h3 class="o_kpi_value"><t t-esc="formatCurrency(state.aiData.predicted_kpis?.sales_next_month || 0)"/></h3>
                                            <div class="o_kpi_sub">AI Predictive projection</div>
                                        </div>
                                        <div class="o_kpi_glow"/>
                                    </div>
                                </div>
                                <div class="col-12 col-md-6 col-lg-3">
                                    <div class="o_kpi_card gradient-mfg" style="cursor: default;">
                                        <div class="o_kpi_icon_wrap" style="background: rgba(255,255,255,0.2);"><i class="fa fa-industry"/></div>
                                        <div class="o_kpi_content">
                                            <span class="o_kpi_label">Forecasted Production</span>
                                            <h3 class="o_kpi_value"><t t-esc="state.aiData.predicted_kpis?.production_next_month || 0"/> t</h3>
                                            <div class="o_kpi_sub">Next month estimated tonnage</div>
                                        </div>
                                        <div class="o_kpi_glow"/>
                                    </div>
                                </div>
                                <div class="col-12 col-md-6 col-lg-3">
                                    <div class="o_kpi_card gradient-red" style="cursor: default;">
                                        <div class="o_kpi_icon_wrap" style="background: rgba(255,255,255,0.2);"><i class="fa fa-percent"/></div>
                                        <div class="o_kpi_content">
                                            <span class="o_kpi_label">Forecasted Rejection Rate</span>
                                            <h3 class="o_kpi_value"><t t-esc="state.aiData.predicted_kpis?.rejection_rate_next_month || 0"/>%</h3>
                                            <div class="o_kpi_sub">Based on casting trends</div>
                                        </div>
                                        <div class="o_kpi_glow"/>
                                    </div>
                                </div>
                                <div class="col-12 col-md-6 col-lg-3">
                                    <div class="o_kpi_card gradient-purchase" style="cursor: default;">
                                        <div class="o_kpi_icon_wrap" style="background: rgba(255,255,255,0.2);"><i class="fa fa-shopping-basket"/></div>
                                        <div class="o_kpi_content">
                                            <span class="o_kpi_label">Material Purchase Demand</span>
                                            <h3 class="o_kpi_value"><t t-esc="formatCurrency(state.aiData.predicted_kpis?.material_demand_forecast || 0)"/></h3>
                                            <div class="o_kpi_sub">AI Estimated supply cost</div>
                                        </div>
                                        <div class="o_kpi_glow"/>
                                    </div>
                                </div>
                            </div>

                            <!-- Executive Summary & Charts -->
                            <div class="row g-4 mb-4">
                                <div class="col-12 col-xl-7">
                                    <div class="o_dashboard_section_card h-100 p-4 border rounded-4" style="background-color: #ffffff;">
                                        <h4 class="o_section_title mb-3 font-weight-bold" style="color: #6366f1;">
                                            <i class="fa fa-lightbulb-o me-2"/>AI Executive Summary &amp; Forecast
                                        </h4>
                                        <hr class="my-3" style="border-top: 1px solid #e2e8f0;"/>
                                        <div class="o_ai_summary_content" style="line-height: 1.6; font-size: 14px; color: #334155;">
                                            <t t-out="state.aiSummaryHtml" />
                                        </div>
                                    </div>
                                </div>
                                <div class="col-12 col-xl-5">
                                    <div class="o_dashboard_section_card h-100 p-4 border rounded-4" style="background-color: #ffffff;">
                                        <h4 class="o_section_title mb-3 font-weight-bold" style="color: #4f46e5;">
                                            <i class="fa fa-line-chart me-2"/>3-Month Predictive Trend
                                        </h4>
                                        <hr class="my-3" style="border-top: 1px solid #e2e8f0;"/>
                                        <div class="chart-container" style="position: relative; height: 280px;">
                                            <canvas t-ref="aiPredictiveChart"/>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <!-- Quality Alerts Section -->
                            <div class="row g-4 mb-4">
                                <div class="col-12">
                                    <div class="o_dashboard_section_card p-4 border rounded-4" style="background-color: #ffffff;">
                                        <div class="d-flex align-items-center justify-content-between mb-3">
                                            <h4 class="o_section_title mb-0 font-weight-bold" style="color: #ea580c;">
                                                <i class="fa fa-exclamation-circle me-2"/>Quality Analysis Out-of-Bounds Alerts
                                            </h4>
                                            <div class="d-flex align-items-center gap-3">
                                                <div class="btn-group btn-group-sm rounded-3 shadow-sm border" style="background-color: #f8fafc;" role="group">
                                                    <button type="button" class="btn btn-sm px-3 font-weight-bold" t-att-class="state.qualityAlertFilter === 'all' ? 'btn-primary text-white' : 'btn-light text-secondary'" t-on-click="() => this.setAlertFilter('all')">All</button>
                                                    <button type="button" class="btn btn-sm px-3 font-weight-bold" t-att-class="state.qualityAlertFilter === 'Chemical' ? 'btn-primary text-white' : 'btn-light text-secondary'" t-on-click="() => this.setAlertFilter('Chemical')">Chemical</button>
                                                    <button type="button" class="btn btn-sm px-3 font-weight-bold" t-att-class="state.qualityAlertFilter === 'Mechanical' ? 'btn-primary text-white' : 'btn-light text-secondary'" t-on-click="() => this.setAlertFilter('Mechanical')">Mechanical</button>
                                                    <button type="button" class="btn btn-sm px-3 font-weight-bold" t-att-class="state.qualityAlertFilter === 'Micro' ? 'btn-primary text-white' : 'btn-light text-secondary'" t-on-click="() => this.setAlertFilter('Micro')">Micro</button>
                                                </div>
                                                <span class="badge bg-danger font-weight-bold px-3 py-2 rounded-pill" style="font-size: 13px;">
                                                    <t t-esc="filteredAlerts.length"/> Deviations Detected
                                                </span>
                                            </div>
                                        </div>
                                        <p class="text-muted mb-3" style="font-size: 13px;">
                                            This table displays all Chemical, Mechanical, and Microstructure elements that have exceeded their maximum limit or fallen below their minimum limit in production entries.
                                        </p>
                                        <hr class="my-3" style="border-top: 1px solid #e2e8f0;"/>
                                        
                                        <t t-if="!filteredAlerts || !filteredAlerts.length">
                                            <div class="d-flex align-items-center gap-3 p-3 rounded-3" style="background-color: #f0fdf4; border: 1px solid #bbf7d0; color: #166534;">
                                                <i class="fa fa-check-circle" style="font-size: 24px;"/>
                                                <div>
                                                    <h6 class="font-weight-bold mb-1">Quality Standards Maintained</h6>
                                                    <p class="m-0 mb-0" style="font-size: 13px;">All chemical, mechanical, and micro elements are within their standardized ranges for the selected filter.</p>
                                                </div>
                                            </div>
                                        </t>
                                        <t t-else="">
                                            <div class="table-responsive" style="max-height: 350px; overflow-y: auto;">
                                                <table class="table o_ranking_table table-hover m-0" style="font-size: 13px;">
                                                    <thead class="sticky-top bg-white" style="z-index: 1;">
                                                        <tr>
                                                            <th>Type</th>
                                                            <th>Reading</th>
                                                            <th>Entry No</th>
                                                            <th>Heat No</th>
                                                            <th>Element/Property</th>
                                                            <th class="text-end">Min</th>
                                                            <th class="text-end">Max</th>
                                                            <th class="text-end">Achieved</th>
                                                            <th class="text-center">Status</th>
                                                        </tr>
                                                    </thead>
                                                    <tbody>
                                                        <t t-foreach="filteredAlerts" t-as="alert" t-key="alert.entry_no + '_' + alert.element + '_' + alert.reading_label">
                                                            <tr style="transition: background-color 0.2s;">
                                                                <td class="font-weight-bold"><t t-esc="alert.type"/></td>
                                                                <td><span class="badge bg-secondary"><t t-esc="alert.reading_label"/></span></td>
                                                                <td class="text-primary font-weight-bold" style="cursor: pointer;" t-on-click="() => this.openEntryNo(alert.entry_no)">
                                                                    <t t-esc="alert.entry_no"/>
                                                                </td>
                                                                <td class="font-weight-bold text-dark"><t t-esc="alert.heat_no"/></td>
                                                                <td class="font-weight-bold"><t t-esc="alert.element"/></td>
                                                                <td class="text-end"><t t-esc="alert.min"/></td>
                                                                <td class="text-end"><t t-esc="alert.max"/></td>
                                                                <td class="text-end text-danger font-weight-bold"><t t-esc="alert.achieved"/></td>
                                                                <td class="text-center">
                                                                    <span class="badge bg-danger-subtle text-danger border border-danger-subtle font-weight-bold px-2 py-1">
                                                                        <t t-esc="alert.status"/>
                                                                    </span>
                                                                </td>
                                                            </tr>
                                                        </t>
                                                    </tbody>
                                                </table>
                                            </div>
                                        </t>
                                    </div>
                                </div>
                            </div>

                            <!-- Recommendations & Anomaly Detections -->
                            <div class="row g-4 mb-4">
                                <div class="col-12 col-xl-6">
                                    <div class="o_dashboard_section_card h-100 p-4 border rounded-4" style="background-color: #ffffff;">
                                        <h4 class="o_section_title mb-3 font-weight-bold" style="color: #10b981;">
                                            <i class="fa fa-tasks me-2"/>Action Plan &amp; Recommendations
                                        </h4>
                                        <hr class="my-3" style="border-top: 1px solid #e2e8f0;"/>
                                        <div class="d-flex flex-column gap-3">
                                            <t t-foreach="state.aiData.recommendations || []" t-as="rec" t-key="rec.title">
                                                <div class="p-3 border rounded-3 d-flex gap-3 align-items-start" style="background-color: #f8fafc; border-color: #e2e8f0 !important; transition: all 0.2s;">
                                                    <div class="mt-1">
                                                        <span t-if="rec.priority === 'Critical'" class="badge bg-danger">Critical</span>
                                                        <span t-elif="rec.priority === 'Warning'" class="badge bg-warning text-dark">Warning</span>
                                                        <span t-else="" class="badge bg-success">Opportunity</span>
                                                    </div>
                                                    <div style="flex: 1;">
                                                        <h6 class="font-weight-bold text-dark mb-1"><t t-esc="rec.title"/></h6>
                                                        <p class="text-muted mb-2" style="font-size: 13px; line-height: 1.4;"><t t-esc="rec.description"/></p>
                                                        <div class="text-info font-weight-bold" style="font-size: 12px;"><i class="fa fa-bolt me-1"/>Impact: <t t-esc="rec.impact"/></div>
                                                    </div>
                                                </div>
                                            </t>
                                        </div>
                                    </div>
                                </div>
                                <div class="col-12 col-xl-6">
                                    <div class="o_dashboard_section_card h-100 p-4 border rounded-4" style="background-color: #ffffff;">
                                        <h4 class="o_section_title mb-3 font-weight-bold" style="color: #ef4444;">
                                            <i class="fa fa-shield me-2"/>Risk Detection &amp; Bottlenecks
                                        </h4>
                                        <hr class="my-3" style="border-top: 1px solid #e2e8f0;"/>
                                        <div class="d-flex flex-column gap-3">
                                            <t t-foreach="state.aiData.anomalies || []" t-as="anom" t-key="anom.title">
                                                <div class="p-3 border rounded-3 d-flex gap-3 align-items-start" style="background-color: #fffafb; border-color: #fec2d2 !important; transition: all 0.2s;">
                                                    <div class="mt-1">
                                                        <span class="badge bg-danger-subtle text-danger border border-danger-subtle">Risk</span>
                                                    </div>
                                                    <div style="flex: 1;">
                                                        <h6 class="font-weight-bold text-dark mb-1"><t t-esc="anom.title"/></h6>
                                                        <p class="text-muted mb-2" style="font-size: 13px; line-height: 1.4;"><t t-esc="anom.description"/></p>
                                                        <div class="text-success font-weight-bold" style="font-size: 12px;"><i class="fa fa-life-ring me-1"/>Mitigation: <t t-esc="anom.mitigation"/></div>
                                                    </div>
                                                </div>
                                            </t>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <!-- Ask AI Interactive query section -->
                            <div class="row g-4">
                                <div class="col-12">
                                    <div class="o_dashboard_section_card p-4 rounded-4 border" style="background-color: #ffffff;">
                                        <h4 class="o_section_title mb-3 font-weight-bold" style="color: #6366f1;">
                                            <i class="fa fa-comments me-2"/>Interactive Operations Q&amp;A
                                        </h4>
                                        <p class="text-muted mb-3" style="font-size: 13px;">Ask your AI assistant questions about casting rejections, sales trends, supplier performance, or optimization advice.</p>
                                        
                                        <!-- Question Log -->
                                        <t t-if="state.aiChats?.length">
                                            <div class="o_ai_chat_log mb-3 p-3 border rounded-3" style="max-height: 300px; overflow-y: auto; background-color: #f8fafc; border-color: #e2e8f0 !important;">
                                                <t t-foreach="state.aiChats" t-as="chat" t-key="chat.id">
                                                    <div class="mb-3">
                                                        <div class="d-flex justify-content-end mb-2">
                                                            <div class="p-3 text-white rounded-4 font-weight-bold" style="font-size: 13px; max-width: 80%; background: linear-gradient(90deg, #6366f1, #4f46e5); box-shadow: 0 2px 8px rgba(99, 102, 241, 0.25);">
                                                                <t t-esc="chat.question"/>
                                                            </div>
                                                        </div>
                                                        <div class="d-flex justify-content-start mb-2">
                                                            <div class="p-3 border rounded-4 bg-white" style="font-size: 13px; max-width: 80%; line-height: 1.5; border-color: #e2e8f0 !important; box-shadow: 0 2px 8px rgba(0,0,0,0.03);">
                                                                <strong>AI Assistant:</strong><br/>
                                                                <div class="mt-1"><t t-out="chat.answerHtml"/></div>
                                                            </div>
                                                        </div>
                                                    </div>
                                                </t>
                                            </div>
                                        </t>

                                        <div class="input-group">
                                            <input type="text" class="form-control" placeholder="Ask AI: e.g., Why is production dropping and how can we reduce casting defects?" 
                                                   t-model="state.currentQuestion" t-on-keypress="onChatKeyPress" t-att-disabled="state.chatLoading"
                                                   style="border-top-left-radius: 12px; border-bottom-left-radius: 12px; height: 48px; border: 1px solid #cbd5e1; font-weight: 500; font-size: 14px; padding-left: 16px;"/>
                                            <button class="btn btn-primary font-weight-bold d-flex align-items-center gap-2" t-on-click="askAIQuestion" t-att-disabled="state.chatLoading"
                                                    style="background: linear-gradient(90deg, #6366f1, #a855f7); border: none; border-top-right-radius: 12px; border-bottom-right-radius: 12px; padding: 0 28px; transition: all 0.2s;">
                                                <t t-if="state.chatLoading">
                                                    <span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>
                                                </t>
                                                <t t-else="">
                                                    <i class="fa fa-paper-plane"/>Ask AI
                                                </t>
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </t>
                    </t>
                </t>
            </main>
        </div>
    `;

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");

        // Dynamic chart references
        this.purchaseItemGroupsChartRef = useRef("purchaseItemGroupsChart");
        this.salesTopItemsChartRef = useRef("salesTopItemsChart");
        this.salesCustomerTypesChartRef = useRef("salesCustomerTypesChart");
        this.salesDailyComparisonChartRef = useRef("salesDailyComparisonChart");
        this.inquiryTrendChartRef = useRef("inquiryTrendChart");
        this.inquiryTypesChartRef = useRef("inquiryTypesChart");
        this.inquiryAboutChartRef = useRef("inquiryAboutChart");
        this.execDailySalesChartRef = useRef("execDailySalesChart");
        this.execRejectionReasonsChartRef = useRef("execRejectionReasonsChart");
        this.prodDailyChartRef = useRef("prodDailyChart");
        this.prodTopRejectedChartRef = useRef("prodTopRejectedChart");
        this.aiPredictiveChartRef = useRef("aiPredictiveChart");

        this.activeCharts = {};

        // Initialize state
        this.state = useState({
            loading: false,
            active_dashboard: 4, // Default to 4. Overall Executive Overview
            filters: {
                time_filter: "this_month",
                start_date: this._getDefaultStartDate(),
                end_date: this._getDefaultEndDate(),
                year: "all",
                month: "all"
            },
            data: {},
            aiData: {},
            aiSummaryHtml: "",
            aiLoading: false,
            aiChats: [],
            currentQuestion: "",
            chatLoading: false,
            qualityAlertFilter: "all"
        });

        onWillStart(async () => {
            await loadBundle("web.chartjs_lib");
        });

        onMounted(async () => {
            await this.refreshData();
        });

        onWillUnmount(() => {
            this.destroyCharts();
        });
    }

    _getDefaultStartDate() {
        const d = new Date();
        d.setDate(1); // First day of this month
        return d.toISOString().split("T")[0];
    }

    _getDefaultEndDate() {
        const d = new Date();
        return d.toISOString().split("T")[0];
    }

    async refreshData() {
        this.state.loading = true;
        try {
            const data = await this.orm.call(
                "casting.dashboard.service",
                "get_dashboard_data",
                [this.state.filters]
            );
            this.state.data = data;
            
            setTimeout(() => {
                this.renderCharts();
            }, 50);
        } catch (error) {
            this.notification.add("Failed to retrieve dashboard analytics.", { type: "danger" });
            console.error(error);
        } finally {
            this.state.loading = false;
        }
    }

    onFilterChange() {
        if (this.state.filters.year === "all") {
            this.state.filters.month = "all";
        }
    }

    async applyFilters() {
        await this.refreshData();
    }

    async clearFilters() {
        this.state.filters.time_filter = "this_month";
        this.state.filters.start_date = this._getDefaultStartDate();
        this.state.filters.end_date = this._getDefaultEndDate();
        this.state.filters.year = "all";
        this.state.filters.month = "all";
        await this.refreshData();
    }



    onDashboardSelect(e) {
        this.state.active_dashboard = parseInt(e.target.value);
        if (this.state.active_dashboard === 6 && !this.state.aiData?.predicted_kpis) {
            this.generateAIInsights();
        } else {
            setTimeout(() => {
                this.renderCharts();
            }, 50);
        }
    }

    goToSettings() {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Settings",
            res_model: "res.config.settings",
            views: [[false, "form"]],
            target: "current",
            context: { module: 'casting_management' }
        });
    }

    async generateAIInsights() {
        this.state.aiLoading = true;
        try {
            const data = await this.orm.call(
                "casting.dashboard.service",
                "get_ai_insights",
                [this.state.filters]
            );
            this.state.aiData = data;
            console.log("=== AI Dashboard Diagnostic Data ===");
            console.log("Received AI Data:", data);
            if (data && data.debug_counts) {
                console.log("Database Counts:", data.debug_counts);
            }
            if (data && !data.error) {
                this.state.aiSummaryHtml = markup(this.markdownToHtml(data.summary || ""));
                setTimeout(() => {
                    this.renderCharts();
                }, 50);
            }
        } catch (error) {
            this.notification.add("Failed to generate AI predictive insights.", { type: "danger" });
            console.error(error);
        } finally {
            this.state.aiLoading = false;
        }
    }

    async askAIQuestion() {
        const q = this.state.currentQuestion ? this.state.currentQuestion.trim() : "";
        if (!q) return;
        this.state.chatLoading = true;
        try {
            const data = await this.orm.call(
                "casting.dashboard.service",
                "ask_ai_question",
                [q, this.state.filters]
            );
            if (data.error) {
                this.notification.add(data.message || "AI failed to respond.", { type: "danger" });
            } else {
                const answerHtml = markup(this.markdownToHtml(data.answer || ""));
                this.state.aiChats.push({
                    id: Date.now(),
                    question: q,
                    answerHtml: answerHtml
                });
                this.state.currentQuestion = "";
            }
        } catch (error) {
            this.notification.add("Failed to query AI.", { type: "danger" });
            console.error(error);
        } finally {
            this.state.chatLoading = false;
        }
    }

    onChatKeyPress(e) {
        if (e.key === "Enter") {
            this.askAIQuestion();
        }
    }

    markdownToHtml(md) {
        if (!md) return "";
        let lines = md.split('\n');
        let inList = false;
        let result = [];
        
        for (let line of lines) {
            let trimmed = line.trim();
            if (!trimmed) {
                if (inList) {
                    result.push('</ul>');
                    inList = false;
                }
                result.push('<br/>');
                continue;
            }
            
            // Inline formatting (bold, italic)
            let formatted = trimmed
                .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                .replace(/\*(.*?)\*/g, '<em>$1</em>');
                
            if (formatted.startsWith('### ')) {
                if (inList) { result.push('</ul>'); inList = false; }
                result.push('<h5>' + formatted.slice(4) + '</h5>');
            } else if (formatted.startsWith('## ')) {
                if (inList) { result.push('</ul>'); inList = false; }
                result.push('<h4>' + formatted.slice(3) + '</h4>');
            } else if (formatted.startsWith('# ')) {
                if (inList) { result.push('</ul>'); inList = false; }
                result.push('<h3>' + formatted.slice(2) + '</h3>');
            } else if (formatted.startsWith('- ') || formatted.startsWith('* ')) {
                if (!inList) {
                    result.push('<ul class="ps-3 mb-2">');
                    inList = true;
                }
                result.push('<li class="mb-1">' + formatted.slice(2) + '</li>');
            } else {
                if (inList) { result.push('</ul>'); inList = false; }
                result.push('<p class="mb-2">' + formatted + '</p>');
            }
        }
        if (inList) {
            result.push('</ul>');
        }
        return result.join('');
    }

    destroyCharts() {
        Object.keys(this.activeCharts).forEach(key => {
            if (this.activeCharts[key]) {
                this.activeCharts[key].destroy();
                delete this.activeCharts[key];
            }
        });
    }

    renderCharts() {
        this.destroyCharts();
        const activeIdx = parseInt(this.state.active_dashboard);

        // Render charts based on active dashboard
        if (activeIdx === 6) {
            // AI Dashboard Chart
            const canvas = this.aiPredictiveChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.aiData?.predicted_charts?.labels || [];
                const sales = this.state.aiData?.predicted_charts?.predicted_sales || [];
                const production = this.state.aiData?.predicted_charts?.predicted_production || [];
                this.activeCharts["aiPredictive"] = new window.Chart(ctx, {
                    type: "line",
                    data: {
                        labels: labels,
                        datasets: [
                            {
                                label: "Predicted Sales (in lacs)",
                                data: sales,
                                borderColor: "#6366f1",
                                backgroundColor: "rgba(99, 102, 241, 0.1)",
                                fill: true,
                                yAxisID: "y-sales",
                                tension: 0.3
                            },
                            {
                                label: "Predicted Production (tons)",
                                data: production,
                                borderColor: "#a855f7",
                                backgroundColor: "rgba(168, 85, 247, 0.1)",
                                fill: true,
                                yAxisID: "y-production",
                                tension: 0.3
                            }
                        ]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            "y-sales": {
                                type: "linear",
                                position: "left",
                                title: { display: true, text: "Sales (in lacs)", font: { weight: 'bold' } }
                            },
                            "y-production": {
                                type: "linear",
                                position: "right",
                                title: { display: true, text: "Production (tons)", font: { weight: 'bold' } },
                                grid: { drawOnChartArea: false }
                            }
                        }
                    }
                });
            }
        } else if (activeIdx === 1) {
            // Purchase Dashboard Chart
            const canvas = this.purchaseItemGroupsChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.data.purchase_dashboard?.item_groups_chart?.labels || [];
                const values = this.state.data.purchase_dashboard?.item_groups_chart?.values || [];
                this.activeCharts["purchaseItemGroups"] = new window.Chart(ctx, {
                    type: "pie",
                    data: {
                        labels: labels,
                        datasets: [{
                            data: values,
                            backgroundColor: ["#f59e0b", "#3b82f6", "#10b981", "#ef4444", "#8b5cf6", "#6b7280"]
                        }]
                    },
                    options: { responsive: true, maintainAspectRatio: false }
                });
            }
        } else if (activeIdx === 2) {
            // Sales Dashboard Charts
            // 1. Top Sales Items (horizontal bar)
            let canvas = this.salesTopItemsChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.data.sales_dashboard?.top_sales_items?.labels || [];
                const values = this.state.data.sales_dashboard?.top_sales_items?.values || [];
                this.activeCharts["salesTopItems"] = new window.Chart(ctx, {
                    type: "bar",
                    data: {
                        labels: labels,
                        datasets: [{
                            label: "Total Sales (in lacs)",
                            data: values,
                            backgroundColor: "#ea580c",
                            borderRadius: 6
                        }]
                    },
                    options: {
                        indexAxis: 'y',
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { display: false } }
                    }
                });
            }
            // 2. Customer Type (pie)
            canvas = this.salesCustomerTypesChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.data.sales_dashboard?.customer_types_chart?.labels || [];
                const values = this.state.data.sales_dashboard?.customer_types_chart?.values || [];
                this.activeCharts["salesCustomerTypes"] = new window.Chart(ctx, {
                    type: "pie",
                    data: {
                        labels: labels,
                        datasets: [{
                            data: values,
                            backgroundColor: ["#3b82f6", "#ea580c"]
                        }]
                    },
                    options: { responsive: true, maintainAspectRatio: false }
                });
            }
            // 3. Daily sales comparison (line)
            canvas = this.salesDailyComparisonChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.data.sales_dashboard?.daily_sales_comparison?.labels || [];
                const curr_val = this.state.data.sales_dashboard?.daily_sales_comparison?.curr_values || [];
                const prev_val = this.state.data.sales_dashboard?.daily_sales_comparison?.prev_values || [];
                this.activeCharts["salesDailyComparison"] = new window.Chart(ctx, {
                    type: "line",
                    data: {
                        labels: labels,
                        datasets: [
                            { label: "Current Month", data: curr_val, borderColor: "#ea580c", backgroundColor: "rgba(234, 88, 12, 0.1)", fill: true, tension: 0.3 },
                            { label: "Last Month", data: prev_val, borderColor: "#94a3b8", fill: false, tension: 0.3 }
                        ]
                    },
                    options: { responsive: true, maintainAspectRatio: false }
                });
            }
        } else if (activeIdx === 3) {
            // Inquiry Dashboard Charts
            // 1. Inquiry vs Quote Trend (line)
            let canvas = this.inquiryTrendChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.data.inquiry_dashboard?.trend_chart?.labels || [];
                const inqs = this.state.data.inquiry_dashboard?.trend_chart?.inquiries || [];
                const qts = this.state.data.inquiry_dashboard?.trend_chart?.quotes || [];
                this.activeCharts["inquiryTrend"] = new window.Chart(ctx, {
                    type: "line",
                    data: {
                        labels: labels,
                        datasets: [
                            { label: "No of Inquiries", data: inqs, borderColor: "#3b82f6", tension: 0.3 },
                            { label: "Quote sent", data: qts, borderColor: "#f59e0b", tension: 0.3 }
                        ]
                    },
                    options: { responsive: true, maintainAspectRatio: false }
                });
            }
            // 2. Inquiry Type (pie)
            canvas = this.inquiryTypesChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.data.inquiry_dashboard?.inquiry_types_chart?.labels || [];
                const values = this.state.data.inquiry_dashboard?.inquiry_types_chart?.values || [];
                this.activeCharts["inquiryTypes"] = new window.Chart(ctx, {
                    type: "pie",
                    data: {
                        labels: labels,
                        datasets: [{
                            data: values,
                            backgroundColor: ["#3b82f6", "#f59e0b"]
                        }]
                    },
                    options: { responsive: true, maintainAspectRatio: false }
                });
            }
            // 3. Inquiry About (bar)
            canvas = this.inquiryAboutChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.data.inquiry_dashboard?.inquiry_about_chart?.labels || [];
                const values = this.state.data.inquiry_dashboard?.inquiry_about_chart?.values || [];
                this.activeCharts["inquiryAbout"] = new window.Chart(ctx, {
                    type: "bar",
                    data: {
                        labels: labels,
                        datasets: [{
                            data: values,
                            backgroundColor: "#3b82f6",
                            borderRadius: 6
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { display: false } }
                    }
                });
            }
        } else if (activeIdx === 4) {
            // Executive Dashboard Charts
            // 1. Daily Sales Chart (line)
            let canvas = this.execDailySalesChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.data.executive_dashboard?.daily_sales_chart?.labels || [];
                const values = this.state.data.executive_dashboard?.daily_sales_chart?.values || [];
                this.activeCharts["execDailySales"] = new window.Chart(ctx, {
                    type: "line",
                    data: {
                        labels: labels,
                        datasets: [{
                            label: "Total Amount (in lacs)",
                            data: values,
                            borderColor: "#f59e0b",
                            backgroundColor: "rgba(245, 158, 11, 0.1)",
                            fill: true,
                            tension: 0.3
                        }]
                    },
                    options: { responsive: true, maintainAspectRatio: false }
                });
            }
            // 2. Rejection reasons (pie)
            canvas = this.execRejectionReasonsChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.data.executive_dashboard?.rejection_reasons_chart?.labels || [];
                const values = this.state.data.executive_dashboard?.rejection_reasons_chart?.values || [];
                if (values.length > 0) {
                    this.activeCharts["execRejectionReasons"] = new window.Chart(ctx, {
                        type: "pie",
                        data: {
                            labels: labels,
                            datasets: [{
                                data: values,
                                backgroundColor: ["#3b82f6", "#ea580c", "#10b981", "#ef4444", "#8b5cf6", "#f59e0b", "#06b6d4", "#ec4899", "#14b8a6", "#6b7280"]
                            }]
                        },
                        options: { responsive: true, maintainAspectRatio: false }
                    });
                }
            }
        } else if (activeIdx === 5) {
            // Production Dashboard Charts
            // 1. Daily production of current month (line)
            let canvas = this.prodDailyChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.data.production_dashboard?.daily_production_chart?.labels || [];
                const values = this.state.data.production_dashboard?.daily_production_chart?.values || [];
                this.activeCharts["prodDaily"] = new window.Chart(ctx, {
                    type: "line",
                    data: {
                        labels: labels,
                        datasets: [{
                            label: "Total Production",
                            data: values,
                            borderColor: "#f59e0b",
                            backgroundColor: "rgba(245, 158, 11, 0.1)",
                            fill: true,
                            tension: 0.3
                        }]
                    },
                    options: { responsive: true, maintainAspectRatio: false }
                });
            }
            // 2. Top Rejected Casting (horizontal bar)
            canvas = this.prodTopRejectedChartRef.el;
            if (canvas) {
                const ctx = canvas.getContext("2d");
                const labels = this.state.data.production_dashboard?.top_rejected_chart?.labels || [];
                const values = this.state.data.production_dashboard?.top_rejected_chart?.values || [];
                this.activeCharts["prodTopRejected"] = new window.Chart(ctx, {
                    type: "bar",
                    data: {
                        labels: labels,
                        datasets: [{
                            label: "Wt in kg",
                            data: values,
                            backgroundColor: "#3b82f6",
                            borderRadius: 6
                        }]
                    },
                    options: {
                        indexAxis: 'y',
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { display: false } }
                    }
                });
            }
        }
    }

    formatCurrency(val) {
        if (!val) return "₹0.00";
        return new Intl.NumberFormat("en-IN", {
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 0
        }).format(val);
    }

    openModelList(modelName) {
        let name = "Production Entries";
        if (modelName === "sale.order") name = "Sales Orders";
        else if (modelName === "purchase.order") name = "Purchase Orders";
        else if (modelName === "crm.lead") name = "Inquiries";
        
        this.action.doAction({
            type: "ir.actions.act_window",
            name: name,
            res_model: modelName,
            view_mode: "list,form",
            views: [[false, "list"], [false, "form"]],
            target: "current"
        });
    }

    openEntryNo(entryNo) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Production Entries",
            res_model: "casting.production.entry",
            domain: [["name", "=", entryNo]],
            view_mode: "list,form",
            views: [[false, "list"], [false, "form"]],
            target: "current"
        });
    }

    get filteredAlerts() {
        const alerts = this.state.aiData?.quality_alerts || [];
        const filter = this.state.qualityAlertFilter || 'all';
        if (filter === 'all') return alerts;
        return alerts.filter(a => a.type === filter);
    }

    setAlertFilter(filterName) {
        this.state.qualityAlertFilter = filterName;
    }
}

registry.category("actions").add("casting_management.dashboard", CastingDashboard);
export default CastingDashboard;
