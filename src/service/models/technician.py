# -*- coding: utf-8 -*-
from odoo import models, fields, api

class Technician(models.Model):
    _name = 'technician'
    _description = 'Ustalar'

    name = fields.Char(string='Usta F.I.O', required=True)
    code = fields.Char(string='Usta kodi', required=True)
    is_active = fields.Boolean(string='Faol usta', default=True)

    center_id = fields.Many2one('center', string='Servis markazi')
    country_id = fields.Many2one('country', related='center_id.country_id', store=True)
    state_id = fields.Many2one('state', related='center_id.state_id', store=True)
    district_id = fields.Many2one('district', related='center_id.district_id', store=True)

    phone = fields.Char(string='Telefon')
    email = fields.Char(string='Elektron pochta')
    specialty = fields.Char(string='Mutaxassislik tavsifi')
    hire_date = fields.Date(string='Ishga kirgan sana', default=fields.Date.today)
    capacity_per_day = fields.Integer(string='Kunlik quvvat', default=1)

    order_ids = fields.One2many('order', 'technician_id', string='Biriktirilgan buyurtmalar')
    order_count = fields.Integer(string="Biriktirilgan buyurtmalar soni", compute='_compute_order_count')

    @api.depends('order_ids')
    def _compute_order_count(self):
        for record in self:
            record.order_count = len(record.order_ids)

    active_order_ids = fields.One2many('order', string="Faol buyurtmalar", compute='_compute_active_orders')
    active_order_count = fields.Integer(string="Faol buyurtmalar soni", compute='_compute_active_orders')

    @api.depends('order_ids.state')
    def _compute_active_orders(self):
        for record in self:
            active = record.order_ids.filtered(lambda o: o.state not in ('done', 'cancelled'))
            record.active_order_ids = [(6, 0, active.ids)]
            record.active_order_count = len(active)

    done_order_ids = fields.One2many('order', string="Yakunlangan buyurtmalar", compute='_compute_done_orders')
    done_order_count = fields.Integer(string="Yakunlangan buyurtmalar soni", compute='_compute_done_orders')

    @api.depends('order_ids.state')
    def _compute_done_orders(self):
        for record in self:
            done = record.order_ids.filtered(lambda o: o.state == 'done')
            record.done_order_ids = [(6, 0, done.ids)]
            record.done_order_count = len(done)

    today_order_ids = fields.One2many('order', string="Bugungi buyurtmalar", compute='_compute_today_orders')
    today_order_count = fields.Integer(string="Bugungi buyurtmalar soni", compute='_compute_today_orders')

    @api.depends('order_ids.order_date')
    def _compute_today_orders(self):
        today = fields.Date.today()
        for record in self:
            today_orders = record.order_ids.filtered(
                lambda o: o.order_date == today and o.state != 'cancelled'
            )
            record.today_order_ids = [(6, 0, today_orders.ids)]
            record.today_order_count = len(today_orders)

    total_revenue = fields.Float(string="Jami tushum", compute='_compute_total_revenue', digits=(0, 10))

    @api.depends('order_ids.payment_ids.amount', 'order_ids.payment_ids.state')
    def _compute_total_revenue(self):
        for record in self:
            payments = record.order_ids.mapped('payment_ids')
            confirmed = payments.filtered(lambda p: p.state == 'confirmed')
            record.total_revenue = sum(confirmed.mapped('amount'))

    avg_rating = fields.Float(string="O'rtacha baho", compute='_compute_avg_rating')

    @api.depends('order_ids.rating_ids.score')
    def _compute_avg_rating(self):
        for record in self:
            ratings = record.order_ids.mapped('rating_ids')
            if ratings:
                record.avg_rating = sum(ratings.mapped('score')) / len(ratings)
            else:
                record.avg_rating = 0.0

    utilization_rate = fields.Float(string='Bandlik foizi', compute='_compute_utilization_rate')

    @api.depends('active_order_count', 'capacity_per_day')
    def _compute_utilization_rate(self):
        for record in self:
            if record.capacity_per_day > 0:
                record.utilization_rate = (record.active_order_count / record.capacity_per_day) * 100
            else:
                record.utilization_rate = 0

    last_order_date = fields.Date(string="Oxirgi buyurtma sanasi", compute='_compute_last_order_date')

    @api.depends('order_ids.order_date')
    def _compute_last_order_date(self):
        for record in self:
            last_order = record.order_ids.sorted('order_date', reverse=True)[:1]
            record.last_order_date = last_order.order_date if last_order else False

    is_busy = fields.Boolean(string="Hozir band", compute='_compute_is_busy')

    @api.depends('active_order_count', 'capacity_per_day')
    def _compute_is_busy(self):
        for record in self:
            record.is_busy = record.active_order_count >= record.capacity_per_day

    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)', 'Usta F.I.O takrorlanmas bo\'lishi kerak!'),
        ('code_unique', 'UNIQUE(code)', 'Usta kodi takrorlanmas bo\'lishi kerak!'),
    ]

    def action_deactivate(self):
        self.write({'is_active': False})

    def action_activate(self):
        self.write({'is_active': True})



