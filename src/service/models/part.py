# -*- coding: utf-8 -*-
from odoo import models, fields, api

class Part(models.Model):
    _name = 'part'
    _description = 'Detallar'

    name = fields.Char(string='Detail nomi', required=True)
    code = fields.Char(string='Detail kodi', required=True)
    is_active = fields.Boolean(string='Faol detail', default=True)
    description = fields.Text(string='Tavsif')

    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)', 'Detail nomi takrorlanmas bo\'lishi kerak!'),
        ('code_unique', 'UNIQUE(code)', 'Detail kodi takrorlanmas bo\'lishi kerak!'),
    ]

    def action_deactivate(self):
        self.write({'is_active': False})

    def action_activate(self):
        self.write({'is_active': True})


