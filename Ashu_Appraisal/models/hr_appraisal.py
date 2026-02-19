from odoo import api, fields, models


class HrAppraisal(models.Model):
    _inherit = "hr.appraisal"

    # ─── Many2many link to goals (Odoo 19 has NO built-in appraisal→goal link) ─

    kpi_goal_ids = fields.Many2many(
        comodel_name="hr.appraisal.goal",
        relation="asu_appraisal_kpi_goal_rel",
        column1="appraisal_id",
        column2="goal_id",
        string="KPI Goals",
        help="Goals linked to this appraisal for KPI scoring purposes.",
    )

    # ─── KPI Summary Fields ───────────────────────────────────────────────────

    overall_kpi_score = fields.Float(
        string="Overall KPI Score (%)",
        compute="_compute_overall_kpi_score",
        store=True,
        digits=(16, 2),
        help="Weighted sum of all goal scores: Σ (score × weightage / 100).",
    )
    kpi_total_weightage = fields.Float(
        string="Total Weightage (%)",
        compute="_compute_overall_kpi_score",
        store=True,
        digits=(16, 2),
        help="Sum of all goal weightages. Should reach 100% for a balanced KPI.",
    )

    # ─── Compute ──────────────────────────────────────────────────────────────

    @api.depends(
        "kpi_goal_ids",
        "kpi_goal_ids.score",
        "kpi_goal_ids.weightage",
    )
    def _compute_overall_kpi_score(self):
        for appraisal in self:
            goals = appraisal.kpi_goal_ids
            total_weightage = sum(goals.mapped("weightage"))
            total_score = sum(
                goal.score * (goal.weightage / 100.0) for goal in goals
            )
            appraisal.overall_kpi_score = total_score
            appraisal.kpi_total_weightage = total_weightage

    # ─── Department Placeholder Replacement ───────────────────────────────────

    def _get_appraisal_template(self, template):
        """
        Override Odoo's _get_appraisal_template() to replace {department}
        with the employee's actual department name.

        Both _compute_employee_feedback and _compute_manager_feedback call
        this method to get HTML content before storing it into the feedback
        fields. Intercepting here means the replacement happens before
        anything is written to DB and is never overwritten by a recompute.

        Confirmed from Odoo 19 source:
            'employee' → appraisal_template_id.appraisal_employee_feedback_template
            'manager'  → appraisal_template_id.appraisal_manager_feedback_template
        """
        content = super()._get_appraisal_template(template)

        if content and "{department}" in content:
            department = (
                self.employee_id.department_id.name
                if self.employee_id.department_id
                else "the department"
            )
            content = content.replace("{department}", department)

        return content

    # ─── KPI HTML Table Helper ────────────────────────────────────────────────

    def _get_kpi_table_html(self):
        """Return an HTML table summarising KPI goals for this appraisal."""
        self.ensure_one()
        rows = ""
        for goal in self.kpi_goal_ids:
            threshold_str = f"{goal.threshold:.2f}%" if goal.threshold else "—"
            rows += f"""
                <tr>
                    <td style="padding:6px 10px;">{goal.name or ''}</td>
                    <td style="padding:6px 10px; text-align:right;">{goal.target:.2f}</td>
                    <td style="padding:6px 10px; text-align:right;">{goal.achievement:.2f}</td>
                    <td style="padding:6px 10px; text-align:right;">{goal.score:.2f}%</td>
                    <td style="padding:6px 10px; text-align:right;">{goal.weightage:.2f}%</td>
                    <td style="padding:6px 10px; text-align:right;">{threshold_str}</td>
                    <td style="padding:6px 10px; text-align:right;">{goal.weighted_score:.2f}</td>
                </tr>
            """
        return f"""
            <div style="margin-top:16px;">
                <h4 style="margin-bottom:8px;">KPI Summary</h4>
                <table border="1" cellpadding="0" cellspacing="0"
                       style="border-collapse:collapse; width:100%;
                              font-size:13px; border-color:#dee2e6;">
                    <thead style="background:#f8f9fa;">
                        <tr>
                            <th style="padding:6px 10px; text-align:left;">Goal</th>
                            <th style="padding:6px 10px; text-align:right;">Target</th>
                            <th style="padding:6px 10px; text-align:right;">Achievement</th>
                            <th style="padding:6px 10px; text-align:right;">Score</th>
                            <th style="padding:6px 10px; text-align:right;">Weightage</th>
                            <th style="padding:6px 10px; text-align:right;">Threshold</th>
                            <th style="padding:6px 10px; text-align:right;">Weighted Score</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows}
                    </tbody>
                    <tfoot style="background:#f8f9fa; font-weight:bold;">
                        <tr>
                            <td colspan="6" style="padding:6px 10px; text-align:right;">
                                Overall KPI Score
                            </td>
                            <td style="padding:6px 10px; text-align:right;">
                                {self.overall_kpi_score:.2f}%
                            </td>
                        </tr>
                    </tfoot>
                </table>
            </div>
        """

    # ─── Action: Post KPI Summary to Chatter ─────────────────────────────────

    def action_post_kpi_summary(self):
        """Post the KPI summary table as an internal note in the chatter."""
        for appraisal in self:
            appraisal.message_post(
                body=appraisal._get_kpi_table_html(),
                message_type="comment",
                subtype_xmlid="mail.mt_note",
            )