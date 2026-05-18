# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools import _

class Customer(models.Model):
    _name = 'customer'
    _description = 'Mijozlar'

    name = fields.Char(string='Mijoz F.I.O / Tashkilot nomi', required=True)
    code = fields.Char(string='Mijoz kodi', required=True)
    phone = fields.Char(string='Telefon')
    mobile = fields.Char(string='Qo\'shimcha telefon')
    email = fields.Char(string='Elektron pochta')
    address = fields.Text(string='Manzil')
    order_ids = fields.One2many('order', 'customer_id', string='Buyurtmalar')
    payment_ids = fields.One2many('payment', 'customer_id', string='To\'lovlar')
    rating_ids = fields.One2many('order_rating', 'customer_id', string='Baholar')
    center_ids = fields.Many2many('center', string='Servis markazlari', compute='_compute_center_ids')

    @api.depends('order_ids.center_id')
    def _compute_center_ids(self):
        for record in self:
            centers = record.order_ids.mapped('center_id')
            record.center_ids = [(6, 0, centers.ids)]

    order_count = fields.Integer(string="Buyurtmalar soni", compute='_compute_order_stats')
    active_order_count = fields.Integer(string="Faol buyurtmalar soni", compute='_compute_order_stats')
    done_order_count = fields.Integer(string="Yakunlangan buyurtmalar soni", compute='_compute_order_stats')
    today_order_count = fields.Integer(string="Bugungi buyurtmalar soni", compute='_compute_order_stats')
    active_order_ids = fields.One2many('order', string="Faol buyurtmalar", compute='_compute_order_stats')
    done_order_ids = fields.One2many('order', string="Yakunlangan buyurtmalar", compute='_compute_order_stats')
    today_order_ids = fields.One2many('order', string="Bugungi buyurtmalar", compute='_compute_order_stats')

    @api.depends('order_ids.state', 'order_ids.order_date')
    def _compute_order_stats(self):
        today = fields.Date.today()
        for record in self:
            orders = record.order_ids
            record.order_count = len(orders)

            active = orders.filtered(lambda o: o.state not in ('done', 'cancelled'))
            record.active_order_ids = [(6, 0, active.ids)]
            record.active_order_count = len(active)

            done = orders.filtered(lambda o: o.state == 'done')
            record.done_order_ids = [(6, 0, done.ids)]
            record.done_order_count = len(done)

            today_orders = orders.filtered(lambda o: o.order_date == today and o.state != 'cancelled')
            record.today_order_ids = [(6, 0, today_orders.ids)]
            record.today_order_count = len(today_orders)

    total_payment = fields.Float(string="Jami to'lov", compute='_compute_payment_stats', digits=(10, 2))
    balance_due = fields.Float(string="Qarz (qoldiq)", compute='_compute_payment_stats', digits=(10, 2))

    @api.depends('payment_ids.amount', 'payment_ids.state', 'order_ids.total_amount')
    def _compute_payment_stats(self):
        for record in self:
            confirmed = record.payment_ids.filtered(lambda p: p.state == 'confirmed')
            record.total_payment = sum(confirmed.mapped('amount'))

            total_orders = sum(record.order_ids.mapped('total_amount'))
            record.balance_due = total_orders - record.total_payment

    avg_rating = fields.Float(string="O'rtacha baho", compute='_compute_avg_rating')

    @api.depends('rating_ids.score')
    def _compute_avg_rating(self):
        for record in self:
            if record.rating_ids:
                record.avg_rating = sum(record.rating_ids.mapped('score')) / len(record.rating_ids)
            else:
                record.avg_rating = 0.0

    last_order_date = fields.Date(string="Oxirgi buyurtma sanasi", compute='_compute_last_dates')
    last_payment_date = fields.Date(string="Oxirgi to'lov sanasi", compute='_compute_last_dates')

    @api.depends('order_ids.order_date', 'payment_ids.payment_date')
    def _compute_last_dates(self):
        for record in self:
            last_order = record.order_ids.sorted('order_date', reverse=True)[:1]
            record.last_order_date = last_order.order_date if last_order else False

            confirmed = record.payment_ids.filtered(lambda p: p.state == 'confirmed')
            if confirmed:
                record.last_payment_date = max(confirmed.mapped('payment_date'))
            else:
                record.last_payment_date = False

    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)', 'Mijoz nomi takrorlanmas bo\'lishi kerak!'),
        ('code_unique', 'UNIQUE(code)', 'Mijoz kodi takrorlanmas bo\'lishi kerak!'),
    ]

    def action_close_debt(self):
        for record in self:
            if record.balance_due > 0:
                self.env['payment'].create({
                    'name': self.env['ir.sequence'].next_by_code('payment') or '/',
                    'order_id': False,
                    'customer_id': record.id,
                    'amount': record.balance_due,
                    'payment_date': fields.Date.today(),
                    'state': 'confirmed',
                    'method': 'cash',
                    'note': f"Mijoz qarzini to'lash: {record.name}"
                })

    def action_cleanup_zero_payments(self):
        for record in self:
            record.payment_ids.filtered(lambda p: p.amount == 0).unlink()

    def action_cleanup_cancelled_orders(self):
        for record in self:
            record.order_ids.filtered(lambda o: o.state == 'cancelled').unlink()


