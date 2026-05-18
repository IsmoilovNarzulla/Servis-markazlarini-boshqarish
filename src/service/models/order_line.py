# -*- coding: utf-8 -*-
from odoo import models, fields, api

class OrderLine(models.Model):
    _name = 'order_line'
    _description = 'Buyurtma qatorlari'

    order_id = fields.Many2one('order', string='Buyurtma', required=True, ondelete='cascade')
    part_id = fields.Many2one('part', string='Detail', required=True)
    quantity = fields.Integer(string='Soni', default=1)
    price_unit = fields.Float(string='Narxi', digits=(10, 2), default=0.0)
    description = fields.Char(string='Qisqa tavsif')
    note = fields.Text(string='Eslatma')

    total_price = fields.Float(string='Jami summa', compute='_compute_total_price', digits=(10, 2))

    @api.depends('quantity', 'price_unit')
    def _compute_total_price(self):
        for record in self:
            record.total_price = record.quantity * record.price_unit

