# -*- coding: utf-8 -*-
from odoo import models, fields, api

class State(models.Model):
    _name = 'state'
    _description = 'Viloyatlar'

    name = fields.Char(string='Viloyat nomi', required=True)
    code = fields.Char(string='Viloyat kodi', required=True)
    is_active = fields.Boolean(string='Faol viloyat', default=True)
    country_id = fields.Many2one('country', string='Davlat', required=True)

    district_ids = fields.One2many('district', 'state_id', string='Tumanlar')
    center_ids = fields.One2many('center', 'state_id', string='Servis markazlari')

    population = fields.Integer(string='Aholi soni')
    area_km2 = fields.Float(string='Maydon (km²)')
    latitude = fields.Float(string='Kenglik')
    longitude = fields.Float(string='Uzunlik')

    district_count = fields.Integer(string="Tumanlar soni", compute='_compute_district_count')
    center_count = fields.Integer(string="Servis markazlari soni", compute='_compute_center_count')

    @api.depends('district_ids')
    def _compute_district_count(self):
        for record in self:
            record.district_count = len(record.district_ids)

    @api.depends('center_ids')
    def _compute_center_count(self):
        for record in self:
            record.center_count = len(record.center_ids)

    technician_ids = fields.One2many('technician', 'state_id', string='Ustalar')
    technician_count = fields.Integer(string="Ustalar soni", compute='_compute_technician_count')

    @api.depends('technician_ids')
    def _compute_technician_count(self):
        for record in self:
            record.technician_count = len(record.technician_ids)

    active_order_ids = fields.One2many('order', string="Faol buyurtmalar", compute='_compute_active_orders')
    active_order_count = fields.Integer(string="Faol buyurtmalar soni", compute='_compute_active_orders')

    @api.depends('center_ids.order_ids.state')
    def _compute_active_orders(self):
        for record in self:
            orders = record.center_ids.mapped('order_ids')
            active = orders.filtered(lambda o: o.state not in ('done', 'cancelled'))
            record.active_order_ids = [(6, 0, active.ids)]
            record.active_order_count = len(active)

    done_order_ids = fields.One2many('order', string="Yakunlangan buyurtmalar", compute='_compute_done_orders')
    done_order_count = fields.Integer(string="Yakunlangan buyurtmalar soni", compute='_compute_done_orders')

    @api.depends('center_ids.order_ids.state')
    def _compute_done_orders(self):
        for record in self:
            orders = record.center_ids.mapped('order_ids')
            done = orders.filtered(lambda o: o.state == 'done')
            record.done_order_ids = [(6, 0, done.ids)]
            record.done_order_count = len(done)

    today_order_ids = fields.One2many('order', string="Bugungi buyurtmalar", compute='_compute_today_orders')
    today_order_count = fields.Integer(string="Bugungi buyurtmalar soni", compute='_compute_today_orders')

    @api.depends('center_ids.order_ids.order_date')
    def _compute_today_orders(self):
        today = fields.Date.today()
        for record in self:
            orders = record.center_ids.mapped('order_ids')
            today_orders = orders.filtered(
                lambda o: o.order_date == today and o.state != 'cancelled'
            )
            record.today_order_ids = [(6, 0, today_orders.ids)]
            record.today_order_count = len(today_orders)

    total_revenue = fields.Float(string="Jami tushum", compute='_compute_total_revenue', digits=(0, 10))

    @api.depends('center_ids.payment_ids.amount', 'center_ids.payment_ids.state')
    def _compute_total_revenue(self):
        for record in self:
            payments = record.center_ids.mapped('payment_ids')
            confirmed = payments.filtered(lambda p: p.state == 'confirmed')
            record.total_revenue = sum(confirmed.mapped('amount'))

    avg_rating = fields.Float(string="O'rtacha baho", compute='_compute_avg_rating')

    @api.depends('center_ids.rating_ids.score')
    def _compute_avg_rating(self):
        for record in self:
            ratings = record.center_ids.mapped('rating_ids')
            if ratings:
                record.avg_rating = sum(ratings.mapped('score')) / len(ratings)
            else:
                record.avg_rating = 0.0

    last_order_date = fields.Date(string="Oxirgi buyurtma sanasi", compute='_compute_last_order_date')

    @api.depends('center_ids.order_ids.order_date')
    def _compute_last_order_date(self):
        for record in self:
            orders = record.center_ids.mapped('order_ids').sorted('order_date', reverse=True)
            record.last_order_date = orders[:1].order_date if orders else False

    _sql_constraints = [
        ('population_positive', 'CHECK(population >= 0)', 'Aholi soni manfiy bo\'lishi mumkin emas!'),
        ('area_positive', 'CHECK(area_km2 >= 0)', 'Maydon manfiy bo\'lishi mumkin emas!'),
    ]

    def action_deactivate(self):
        self.write({'is_active': False})

    def action_activate(self):
        self.write({'is_active': True})

    def action_deactivate_idle_centers(self):
        for record in self:
            idle_centers = record.center_ids.filtered(lambda c: not c.active_order_ids)
            idle_centers.write({'is_active': False})

    def action_cleanup_zero_payments(self):
        for record in self:
            payments = record.center_ids.mapped('payment_ids')
            payments.filtered(lambda p: p.amount == 0).unlink()

    def action_finish_all_in_progress(self):
        for record in self:
            orders = record.center_ids.mapped('order_ids')
            orders.filtered(lambda o: o.state == 'in_progress').write({'state': 'done'})


