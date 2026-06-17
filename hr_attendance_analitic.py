# -*- coding:utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class HrAttendanceAnalitic(models.Model):
    _name = 'hr.attendance.analitic'
    _description = 'Evidencija sati po analitičkom kontu'
    _order = 'datum desc, employee_id'

    employee_id = fields.Many2one('hr.employee', string='Radnik', required=True)
    datum = fields.Date(string='Datum', required=True, default=fields.Date.context_today)

    # DROPDOWN 1: Vrsta rada
    vrsta_rada = fields.Selection([
        ('redovni', 'Redovni rad'),
        ('bolovanje', 'Bolovanje'),
        ('praznik', 'Državni praznik'),
        ('nocni', 'Noćni rad'),
        ('godisnji', 'Godišnji odmor'),
        ('prekovremeni', 'Prekovremeni rad'),
        ('neplaceno', 'Neplaćeni sati'),
        ('slobodno', 'Plaćeno odsustvo'),
        ('radpraznikom', 'Rad praznikom'),
    ], string='Vrsta rada', required=True, default='redovni')

    # DROPDOWN 2: Analitički konto (gradilište)
    analytic_account_id = fields.Many2one(
        'account.analytic.account',
        string='Gradilište / Analitički konto',
        required=True,
        domain="[('company_id', 'in', [False, company_id])]"
    )

    sati = fields.Float(string='Broj sati', required=True, default=8.0)
    napomena = fields.Text(string='Napomena')

    # Pomoćna polja za prikaz
    company_id = fields.Many2one(
        'res.company', string='Kompanija',
        default=lambda self: self.env.company
    )

    # Computed polja za pregled / izvještaje
    department_id = fields.Many2one(
        'hr.department', string='Odjel',
        related='employee_id.department_id', store=True, readonly=True
    )

    @api.constrains('sati')
    def _check_sati(self):
        for rec in self:
            if rec.sati < 0:
                raise ValidationError(_('Broj sati ne može biti negativan!'))
            if rec.sati > 24:
                raise ValidationError(_('Broj sati ne može biti veći od 24!'))

    @api.constrains('datum', 'sati', 'employee_id')
    def _check_datum(self):
        """Provjera da radnik nema više od 24 sata na isti datum"""
        for rec in self:
            total = sum(self.search([
                ('employee_id', '=', rec.employee_id.id),
                ('datum', '=', rec.datum),
                ('id', '!=', rec.id),
            ]).mapped('sati')) + rec.sati
            if total > 24:
                raise ValidationError(
                    _('Ukupno sati za radnika %s na datum %s prelazi 24h (ukupno: %s)!')
                    % (rec.employee_id.name, rec.datum, total)
                )

    @api.onchange('vrsta_rada')
    def _onchange_vrsta_rada(self):
        """Automatski podesi default sate prema vrsti rada"""
        defaults = {
            'redovni': 8.0,
            'bolovanje': 8.0,
            'praznik': 8.0,
            'nocni': 7.0,
            'godisnji': 8.0,
            'prekovremeni': 2.0,
            'neplaceno': 8.0,
            'slobodno': 8.0,
            'radpraznikom': 8.0,
        }
        if self.vrsta_rada:
            self.sati = defaults.get(self.vrsta_rada, 8.0)

    def name_get(self):
        result = []
        for rec in self:
            vrsta_label = dict(self._fields['vrsta_rada'].selection).get(rec.vrsta_rada, '')
            name = '%s - %s - %s (%sh)' % (
                rec.datum, rec.employee_id.name, vrsta_label, rec.sati
            )
            result.append((rec.id, name))
        return result
