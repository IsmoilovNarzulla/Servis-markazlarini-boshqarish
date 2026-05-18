# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools import _

class Order(models.Model):
    _name = 'order'
    _description = 'Buyurtmalar'
    _rec_name = 'name'

    name = fields.Char(string='Buyurtma raqami', required=True)
    center_id = fields.Many2one('center', string='Servis markazi', required=True)
    customer_id = fields.Many2one('customer', string='Mijoz', required=True)
    technician_id = fields.Many2one('technician', string='Usta')
    order_date = fields.Date(string="Buyurtma sanasi", default=fields.Date.today, required=True)

    state = fields.Selection([
        ('draft', 'Qoralama'),
        ('received', 'Qabul qilindi'),
        ('diagnosed', 'Diagnostika tayyor'),
        ('in_progress', 'Ta\'mir jarayonida'),
        ('done', 'Yakunlangan'),
        ('cancelled', 'Bekor qilingan')
    ], default='draft', string='Holat', required=True)

    description = fields.Text(string='Tavsif (muammo/izoh)')
    line_ids = fields.One2many('order_line', 'order_id', string='Buyurtma qatorlari')
    labor_fee = fields.Float(string='Ish haqi (xizmat narxi)', digits=(10, 2))
    discount_amount = fields.Float(string='Chegirma', digits=(10, 2), default=0.0)

    payment_ids = fields.One2many('payment', 'order_id', string='To\'lovlar')
    rating_ids = fields.One2many('order_rating', 'order_id', string='Baholar')
    payment_total = fields.Float(string='Jami to\'lov', compute='_compute_payment_total', digits=(10, 2))

    @api.depends('payment_ids.amount', 'payment_ids.state')
    def _compute_payment_total(self):
        for record in self:
            confirmed = record.payment_ids.filtered(lambda p: p.state == 'confirmed')
            record.payment_total = sum(confirmed.mapped('amount'))

    total_amount = fields.Float(string='Umumiy summa', compute='_compute_total_amount', digits=(10, 2))

    @api.depends('labor_fee', 'discount_amount', 'line_ids')
    def _compute_total_amount(self):
        for record in self:
            parts_total = sum(record.line_ids.mapped('total_price'))
            record.total_amount = parts_total + record.labor_fee - record.discount_amount

    balance_due = fields.Float(string='Qarz (qoldiq)', compute='_compute_balance_due', digits=(10, 2))

    @api.depends('total_amount', 'payment_total')
    def _compute_balance_due(self):
        for record in self:
            record.balance_due = record.total_amount - record.payment_total

    last_payment_date = fields.Date(string='Oxirgi to\'lov sanasi', compute='_compute_last_payment_date')

    @api.depends('payment_ids.payment_date', 'payment_ids.state')
    def _compute_last_payment_date(self):
        for record in self:
            confirmed = record.payment_ids.filtered(lambda p: p.state == 'confirmed')
            if confirmed:
                record.last_payment_date = max(confirmed.mapped('payment_date'))
            else:
                record.last_payment_date = False

    is_warranty = fields.Boolean(string='Kafolat mavjud', default=False)
    warranty_days = fields.Integer(string='Kafolat (kun)', default=0)

    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)', 'Buyurtma raqami takrorlanmas bo\'lishi kerak!'),
        ('warranty_check', 'CHECK(NOT is_warranty OR warranty_days > 0)',
         'Kafolat mavjud bo\'lsa, kafolat kunlari musbat bo\'lishi kerak!'),
    ]

    def action_receive(self):
        self.write({'state': 'received'})

    def action_diagnose(self):
        self.write({'state': 'diagnosed'})

    def action_start_progress(self):
        self.write({'state': 'in_progress'})

    def action_finish(self):
        self.write({'state': 'done'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_cleanup_zero_payments(self):
        for record in self:
            record.payment_ids.filtered(lambda p: p.amount == 0).unlink()

    def action_close_if_paid(self):
        for record in self:
            if record.balance_due <= 0:
                record.state = 'done'
            else:
                raise ValidationError(_("Buyurtmani yakunlab bo'lmaydi. Qarz miqdori: %s") % record.balance_due)



