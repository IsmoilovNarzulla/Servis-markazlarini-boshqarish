# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools import _

class Payment(models.Model):
    _name = 'payment'
    _description = 'To\'lovlar'
    _rec_name = 'name'

    name = fields.Char(string='To\'lov raqami', required=True)
    center_id = fields.Many2one('center', related='order_id.center_id', string='Servis markazi', store=True)
    order_id = fields.Many2one('order', string='Buyurtma')
    customer_id = fields.Many2one('customer', related='order_id.customer_id', string='Mijoz', store=True)
    payment_date = fields.Date(string="To'lov sanasi", default=fields.Date.today, required=True)
    amount = fields.Float(string='Summasi', digits=(10, 2), required=True)
    note = fields.Text(string='Izoh')

    state = fields.Selection([
        ('draft', 'Qoralama'),
        ('confirmed', 'Tasdiqlangan'),
        ('cancelled', 'Bekor qilingan')
    ], default='draft', string='Holat', required=True)

    method = fields.Selection([
        ('cash', 'Naqd'),
        ('card', 'Plastik karta'),
        ('bank', 'Bank o\'tkazmasi')
    ], string='To\'lov usuli', required=True, default='cash')

    order_total = fields.Float(string="Buyurtma summasi", related='order_id.total_amount', readonly=True)
    order_balance_due = fields.Float(string="Buyurtma bo'yicha qoldiq", related='order_id.balance_due', readonly=True)
    customer_total_payment = fields.Float(string="Mijozning jami to'lovlari", compute='_compute_customer_total')

    @api.depends('customer_id.payment_ids.amount', 'customer_id.payment_ids.state')
    def _compute_customer_total(self):
        for record in self:
            if record.customer_id:
                confirmed = record.customer_id.payment_ids.filtered(lambda p: p.state == 'confirmed')
                record.customer_total_payment = sum(confirmed.mapped('amount'))
            else:
                record.customer_total_payment = 0.0

    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)', 'To\'lov raqami takrorlanmas bo\'lishi kerak!'),
        ('payment_date_not_future', 'CHECK(payment_date <= CURRENT_DATE)', 'To\'lov sanasi kelajakdagi sana bo\'lishi mumkin emas!'),
    ]

    @api.constrains('order_id', 'amount')
    def _check_payment_amount(self):
        for record in self:
            if record.order_id and record.amount > 0:
                total_paid = sum(record.order_id.payment_ids.filtered(
                    lambda p: p.state == 'confirmed' and p.id != record.id
                ).mapped('amount'))
                if total_paid + record.amount > record.order_id.total_amount:
                    raise ValidationError(_(
                        "Buyurtma bo'yicha qabul qilingan umumiy pul miqdori buyurtma summasidan katta bo'lishi mumkin emas!"
                    ))

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_draft(self):
        self.write({'state': 'draft'})


