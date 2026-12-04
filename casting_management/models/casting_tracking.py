# -*- coding: utf-8 -*-
from odoo import models, api
from odoo.tools import ormcache

# ==================== INHERIT MAIL.THREAD & MAIL.ACTIVITY.MIXIN FOR ALL PERSISTENT CUSTOM MODELS ====================

class CastingMetalGrade(models.Model):
    _inherit = ['casting.metal.grade', 'mail.thread', 'mail.activity.mixin']

class CastingMoldbox(models.Model):
    _inherit = ['casting.moldbox', 'mail.thread', 'mail.activity.mixin']

class CastingMoldboxSet(models.Model):
    _inherit = ['casting.moldbox.set', 'mail.thread', 'mail.activity.mixin']

class CastingChargeMaster(models.Model):
    _inherit = ['casting.charge.master', 'mail.thread', 'mail.activity.mixin']

class CastingProductionProcess(models.Model):
    _inherit = ['casting.production.process', 'mail.thread', 'mail.activity.mixin']

class CastingRouteMaster(models.Model):
    _inherit = ['casting.route.master', 'mail.thread', 'mail.activity.mixin']

class CastingMetalGroup(models.Model):
    _inherit = ['casting.metal.group', 'mail.thread', 'mail.activity.mixin']

class CastingMoldingProcess(models.Model):
    _inherit = ['casting.molding.process', 'mail.thread', 'mail.activity.mixin']

class CastingMoldLine(models.Model):
    _inherit = ['casting.mold.line', 'mail.thread', 'mail.activity.mixin']

class CastingCoat(models.Model):
    _inherit = ['casting.coat', 'mail.thread', 'mail.activity.mixin']

class CastingSupplierConfig(models.Model):
    _inherit = ['casting.supplier.config', 'mail.thread', 'mail.activity.mixin']

class CastingStateCityConfig(models.Model):
    _inherit = ['casting.state.city.config', 'mail.thread', 'mail.activity.mixin']

class CastingFoundryReturn(models.Model):
    _inherit = ['casting.foundry.return', 'mail.thread', 'mail.activity.mixin']

class CastingColorCode(models.Model):
    _inherit = ['casting.color.code', 'mail.thread', 'mail.activity.mixin']

class CastingFurnace(models.Model):
    _inherit = ['casting.furnace', 'mail.thread', 'mail.activity.mixin']

class CastingLadleMaster(models.Model):
    _inherit = ['casting.ladle.master', 'mail.thread', 'mail.activity.mixin']

class CastingHeatTreatmentCycle(models.Model):
    _inherit = ['casting.heat.treatment.cycle', 'mail.thread', 'mail.activity.mixin']

class CastingEquipment(models.Model):
    _inherit = ['casting.equipment', 'mail.thread', 'mail.activity.mixin']

class CastingComponent(models.Model):
    _inherit = ['casting.component', 'mail.thread', 'mail.activity.mixin']

class CastingShift(models.Model):
    _inherit = ['casting.shift', 'mail.thread', 'mail.activity.mixin']

class CastingCoreProduction(models.Model):
    _inherit = ['casting.core.production', 'mail.thread', 'mail.activity.mixin']

class CastingMoldingProduction(models.Model):
    _inherit = ['casting.molding.production', 'mail.thread', 'mail.activity.mixin']

class CastingMeltingEntry(models.Model):
    _inherit = ['casting.melting.entry', 'mail.thread', 'mail.activity.mixin']

class CastingPouringEntry(models.Model):
    _inherit = ['casting.pouring.entry', 'mail.thread', 'mail.activity.mixin']

class CastingProductionEntry(models.Model):
    _inherit = ['casting.production.entry', 'mail.thread', 'mail.activity.mixin']

class CastingBank(models.Model):
    _inherit = ['casting.bank', 'mail.thread', 'mail.activity.mixin']

class CastingSupplierType(models.Model):
    _inherit = ['casting.supplier.type', 'mail.thread', 'mail.activity.mixin']

class CastingSupplierGroup(models.Model):
    _inherit = ['casting.supplier.group', 'mail.thread', 'mail.activity.mixin']

class CastingSupplierSubgroup(models.Model):
    _inherit = ['casting.supplier.subgroup', 'mail.thread', 'mail.activity.mixin']

class CastingCountry(models.Model):
    _inherit = ['casting.country', 'mail.thread', 'mail.activity.mixin']

class CastingState(models.Model):
    _inherit = ['casting.state', 'mail.thread', 'mail.activity.mixin']

class CastingCity(models.Model):
    _inherit = ['casting.city', 'mail.thread', 'mail.activity.mixin']

class CastingPurchaseStore(models.Model):
    _inherit = ['casting.purchase.store', 'mail.thread', 'mail.activity.mixin']

class CastingItemParameter(models.Model):
    _inherit = ['casting.item.parameter', 'mail.thread', 'mail.activity.mixin']

class CastingSandTypeLegacy(models.Model):
    _inherit = ['casting.sand.type', 'mail.thread', 'mail.activity.mixin']


# ==================== DYNAMIC CHATTER TRACKING IMPLEMENTATION ====================

class MailThread(models.AbstractModel):
    _inherit = 'mail.thread'

    @api.model
    @ormcache('self.env.uid', 'self.env.su')
    def _track_get_fields(self):
        """ Override _track_get_fields to automatically track all stored custom fields
            defined in casting_management module, including extended product.template / res.partner fields.
        """
        tracked = super()._track_get_fields() or set()
        
        is_our_model = (self._module == 'casting_management')
        is_extended_model = (self._name in ('product.template', 'res.partner'))
        
        if is_our_model or is_extended_model:
            # Skip non-trackable, huge, or relationship/internal fields
            excluded_types = {'one2many', 'many2many', 'reference', 'binary', 'html'}
            for name, field in self._fields.items():
                # Avoid tracking base audit/messaging fields
                if name in (
                    'id', 'create_uid', 'create_date', 'write_uid', 'write_date',
                    '__last_update', 'message_follower_ids', 'message_ids',
                    'message_ids_offline', 'message_partner_ids',
                    'message_main_attachment_id', 'message_has_error',
                    'message_has_error_counter', 'message_needaction',
                    'message_needaction_counter', 'message_attachment_count',
                    'activity_ids', 'activity_state', 'activity_user_id',
                    'activity_type_id', 'activity_type_icon',
                    'activity_date_deadline', 'my_activity_date_deadline',
                    'activity_summary', 'website_message_ids'
                ):
                    continue
                if name.startswith('message_') or name.startswith('activity_') or name.startswith('my_activity_'):
                    continue
                if field.type in excluded_types:
                    continue
                if getattr(field, 'tracking', None) is False:
                    continue
                if not getattr(field, 'store', True):
                    continue
                
                # For inherited base models, only track fields added by casting_management
                if is_extended_model and getattr(field, 'module', None) != 'casting_management':
                    continue
                
                tracked.add(name)
                
        return tracked
