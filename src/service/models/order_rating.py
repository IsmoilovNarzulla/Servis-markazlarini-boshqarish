# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools import _

class OrderRating(models.Model):
    _name = 'order_rating'
    _description = 'Buyurtma sifatini baholash'
    _rec_name = 'order_id'

    center_id = fields.Many2one('center', related='order_id.center_id', string='Servis markazi', store=True)
    order_id = fields.Many2one('order', string='Buyurtma', required=True, ondelete='cascade')
    customer_id = fields.Many2one('customer', related='order_id.customer_id', string='Mijoz', store=True)
    technician_id = fields.Many2one('technician', related='order_id.technician_id', string='Usta', store=True)

    score = fields.Integer(string='Baholash balli', required=True)
    comment = fields.Text(string='Izoh (fikr-mulohaza)')
    rating_date = fields.Date(string='Baholash sanasi', default=fields.Date.today, required=True)

    _sql_constraints = [
        ('unique_order_rating', 'UNIQUE(order_id)', 'Bitta buyurtmani faqat bir marta baholash mumkin!'),
        ('score_range', 'CHECK(score >= 1 AND score <= 5)', 'Baholash balli 1 dan 5 gacha bo\'lishi kerak!'),
    ]

    @api.constrains('score')
    def _check_score(self):
        for record in self:
            if record.score < 1 or record.score > 5:
                raise ValidationError(_("Baholash balli 1 (yomon) dan 5 (a'lo) gacha bo'lishi kerak!"))


