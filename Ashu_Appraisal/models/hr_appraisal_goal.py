from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class HrAppraisalGoal(models.Model):
    _inherit = "hr.appraisal.goal"

    # ─── KPI Fields ───────────────────────────────────────────────────────────
    # NOTE: target, achievement, compute_method, score, weightage,
    # score_policy, threshold, weighted_score are added here.
    # These fields already exist in DB from previous migration attempts —
    # the ORM will match them by name on upgrade.

    target = fields.Float(
        string="Target",
        digits=(16, 2),
        default=0.0,
    )
    achievement = fields.Float(
        string="Achievement",
        digits=(16, 2),
        default=0.0,
    )
    compute_method = fields.Selection(
        selection=[
            ("percentage", "Percentage of Target"),
            ("fixed", "Fixed Score"),
        ],
        string="Compute Method",
        default="percentage",
        required=True,
    )
    score = fields.Float(
        string="Score (%)",
        compute="_compute_score",
        store=True,
        digits=(16, 2),
    )
    weightage = fields.Float(
        string="Weightage (%)",
        default=0.0,
        required=True,
    )
    score_policy = fields.Selection(
        selection=[
            ("strict", "Strict (capped at 100%)"),
            ("flexible", "Flexible (can exceed 100%)"),
        ],
        string="Score Policy",
        default="strict",
        required=True,
    )
    threshold = fields.Float(
        string="Threshold (%)",
        default=0.0,
        help="Minimum score % required. If score falls below this it becomes 0.",
    )
    weighted_score = fields.Float(
        string="Weighted Score",
        compute="_compute_weighted_score",
        store=True,
        digits=(16, 2),
        help="score × (weightage / 100)",
    )

    # ─── Compute Methods ──────────────────────────────────────────────────────

    @api.depends("target", "achievement", "compute_method", "score_policy", "threshold")
    def _compute_score(self):
        for rec in self:
            if rec.compute_method == "percentage":
                raw_score = (rec.achievement / rec.target * 100.0) if rec.target > 0 else 0.0
            else:
                # Fixed: achievement IS the score directly
                raw_score = rec.achievement

            # Apply threshold: if below threshold, score = 0
            if rec.threshold > 0 and raw_score < rec.threshold:
                raw_score = 0.0

            # Apply score policy cap
            if rec.score_policy == "strict":
                raw_score = min(raw_score, 100.0)

            rec.score = raw_score

    @api.depends("score", "weightage")
    def _compute_weighted_score(self):
        for rec in self:
            rec.weighted_score = rec.score * (rec.weightage / 100.0)

    # ─── Constraints ──────────────────────────────────────────────────────────

    @api.constrains("weightage")
    def _check_weightage_positive(self):
        for rec in self:
            if rec.weightage < 0:
                raise ValidationError(_("Weightage cannot be negative."))