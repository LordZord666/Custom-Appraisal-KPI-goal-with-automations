{
    'name': "ASU Appraisal KPI",
    'version': '19.0.1.0.0',
    'summary': "Enterprise KPI system with custom appraisal goals",
    'description': """
        Custom KPI system fully integrated with Odoo 19 Enterprise appraisal goals.
        Adds target, achievement, score, weightage, compute method, score policy,
        and threshold fields to appraisal goals, plus an overall weighted KPI score
        on the appraisal record.
    """,
    'author': "ASU",
    'category': 'Human Resources/Appraisals',
    'depends': [
        'hr',
        'hr_appraisal',
    ],
    'data': [
        'data/appraisal_template.xml',
        'views/hr_appraisal_goal_views.xml',
        'views/hr_appraisal_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}