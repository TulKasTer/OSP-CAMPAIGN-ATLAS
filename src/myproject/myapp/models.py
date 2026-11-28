from django.conf import settings
from django.db import models


class Campaign(models.Model):
    class CodingStatus(models.TextChoices):
        CANDIDATE = 'candidate', 'LLM Candidate'
        PRIMARY = 'primary', 'Primary coding'
        DOUBLE = 'double', 'Double coding'
        JUDGED = 'judged', 'Judged'
        COMPLETE = 'complete', 'Complete'

    class VerificationStatus(models.TextChoices):
        PENDING = 'pending', 'Pending human verification'
        VERIFIED = 'verified', 'Human verified'
        REJECTED = 'rejected', 'Rejected'

    campaign_id = models.CharField(max_length=32, primary_key=True)
    campaign_name = models.CharField(max_length=500)
    publisher = models.CharField(max_length=255)
    publisher_type = models.CharField(max_length=100)
    publication_date = models.DateField()
    case_source_type = models.CharField(max_length=100)
    campaign_specificity = models.CharField(max_length=100)
    attack_classification = models.CharField(max_length=500)
    targeting_evidence = models.TextField()
    outcome = models.CharField(max_length=255)
    target = models.TextField()
    channels = models.TextField()
    channel_transition = models.CharField(max_length=150)
    tactics = models.JSONField(default=list)
    role_attacker = models.TextField()
    role_impersonated = models.TextField()
    role_victim = models.TextField()
    request = models.TextField()
    pretext = models.TextField()
    persuasion_principles = models.JSONField(default=list)
    timing = models.CharField(max_length=150)
    impact = models.TextField()
    information_website = models.URLField(max_length=1000)
    coding_date = models.DateTimeField()
    coder = models.CharField(max_length=100)
    license = models.TextField()
    note_on_ambiguity = models.TextField(blank=True)
    agreement_rate = models.CharField(max_length=20, blank=True)
    primary_coder_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='primary_campaign_assignments',
    )
    secondary_coder_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='secondary_campaign_assignments',
    )
    coding_status = models.CharField(
        max_length=20,
        choices=CodingStatus.choices,
        default=CodingStatus.PRIMARY,
    )
    secondary_coding = models.JSONField(default=dict, blank=True)
    secondary_coding_locked = models.BooleanField(default=False)
    admin_unlocked = models.BooleanField(default=False)
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.VERIFIED,
    )
    llm_agreement_analysis = models.TextField(blank=True)

    class Meta:
        ordering = ['campaign_id']
        permissions = (
            ('code_assigned_campaign', 'Can code assigned campaigns'),
            ('comment_double_coded_campaign', 'Can comment on double-coded campaigns'),
        )
        indexes = [
            models.Index(fields=['verification_status'], name='cmp_verif_status_idx'),
            models.Index(fields=['coder'], name='cmp_coder_idx'),
            models.Index(fields=['publisher'], name='cmp_publisher_idx'),
            models.Index(fields=['attack_classification'], name='cmp_attack_cls_idx'),
            models.Index(fields=['outcome'], name='cmp_outcome_idx'),
            models.Index(fields=['publication_date'], name='cmp_pub_date_idx'),
            models.Index(fields=['coding_status'], name='cmp_coding_status_idx'),
        ]

    def __str__(self):
        return f'{self.campaign_id} - {self.campaign_name}'


class Report(models.Model):
    class CodingStatus(models.TextChoices):
        CANDIDATE = 'candidate', 'LLM Candidate'
        PRIMARY = 'primary', 'Primary coding'
        DOUBLE = 'double', 'Double coding'
        JUDGED = 'judged', 'Judged'
        COMPLETE = 'complete', 'Complete'

    class VerificationStatus(models.TextChoices):
        PENDING = 'pending', 'Pending human verification'
        VERIFIED = 'verified', 'Human verified'
        REJECTED = 'rejected', 'Rejected'

    report_id = models.CharField(max_length=32, primary_key=True)
    report_name = models.CharField(max_length=500)
    report_type = models.CharField(max_length=100)
    period_report = models.CharField(max_length=100)
    report_year = models.PositiveIntegerField()
    geographic_scope = models.CharField(max_length=150)
    publisher = models.CharField(max_length=255)
    publisher_type = models.CharField(max_length=100)
    data_source = models.TextField()
    incident_counts = models.TextField()
    financial_loss = models.TextField()
    information_website = models.URLField(max_length=1000)
    coding_date = models.DateTimeField()
    coder = models.CharField(max_length=100)
    license = models.TextField()
    note_on_ambiguity = models.TextField(blank=True)
    agreement_rate = models.CharField(max_length=20, blank=True)
    primary_coder_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='primary_report_assignments',
    )
    secondary_coder_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='secondary_report_assignments',
    )
    coding_status = models.CharField(
        max_length=20,
        choices=CodingStatus.choices,
        default=CodingStatus.PRIMARY,
    )
    secondary_coding = models.JSONField(default=dict, blank=True)
    secondary_coding_locked = models.BooleanField(default=False)
    admin_unlocked = models.BooleanField(default=False)
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.VERIFIED,
    )
    llm_agreement_analysis = models.TextField(blank=True)

    class Meta:
        ordering = ['-report_year', 'report_id']
        permissions = (
            ('code_assigned_report', 'Can code assigned reports'),
            ('comment_double_coded_report', 'Can comment on double-coded reports'),
        )
        indexes = [
            models.Index(fields=['verification_status'], name='rep_verif_status_idx'),
            models.Index(fields=['coder'], name='rep_coder_idx'),
            models.Index(fields=['report_year'], name='rep_year_idx'),
            models.Index(fields=['publisher'], name='rep_publisher_idx'),
            models.Index(fields=['coding_status'], name='rep_coding_status_idx'),
        ]

    def __str__(self):
        return f'{self.report_id} - {self.report_name}'


class ExcludedCampaign(models.Model):
    CodingStatus = Campaign.CodingStatus
    VerificationStatus = Campaign.VerificationStatus

    excluded_id = models.CharField(max_length=32, primary_key=True)
    campaign_name = models.CharField(max_length=500)
    publisher = models.CharField(max_length=255)
    information_website = models.URLField(max_length=1000)
    rule_triggered = models.CharField(max_length=255)
    exclusion_reason = models.TextField()
    exclusion_date = models.DateTimeField()
    evaluator = models.CharField(max_length=100)
    agreement_rate = models.CharField(max_length=20, blank=True)
    primary_coder_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='primary_excluded_assignments',
    )
    secondary_coder_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='secondary_excluded_assignments',
    )
    coding_status = models.CharField(
        max_length=20,
        choices=Campaign.CodingStatus.choices,
        default=Campaign.CodingStatus.PRIMARY,
    )
    secondary_coding = models.JSONField(default=dict, blank=True)
    secondary_coding_locked = models.BooleanField(default=False)
    admin_unlocked = models.BooleanField(default=False)
    verification_status = models.CharField(
        max_length=20,
        choices=Campaign.VerificationStatus.choices,
        default=Campaign.VerificationStatus.VERIFIED,
    )
    llm_agreement_analysis = models.TextField(blank=True)

    class Meta:
        ordering = ['excluded_id']
        indexes = [
            models.Index(fields=['verification_status'], name='exc_verif_status_idx'),
            models.Index(fields=['evaluator'], name='exc_evaluator_idx'),
            models.Index(fields=['rule_triggered'], name='exc_rule_idx'),
            models.Index(fields=['publisher'], name='exc_publisher_idx'),
            models.Index(fields=['coding_status'], name='exc_coding_status_idx'),
        ]

    @property
    def coder(self) -> str:
        return self.evaluator

    @coder.setter
    def coder(self, value: str) -> None:
        self.evaluator = value

    def __str__(self):
        return f'{self.excluded_id} - {self.campaign_name}'


class Candidate(models.Model):
    class TargetType(models.TextChoices):
        CAMPAIGN = 'campaign', 'Campaign'
        REPORT = 'report', 'Report'
        EXCLUDED = 'excluded_campaign', 'Excluded Campaign'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending LLM coding'
        CODED = 'coded', 'LLM coded (pending review)'
        VERIFIED = 'verified', 'Human verified'
        REJECTED = 'rejected', 'Rejected'

    candidate_id = models.CharField(max_length=32, primary_key=True)
    target_type = models.CharField(
        max_length=30,
        choices=TargetType.choices,
        default=TargetType.CAMPAIGN,
    )
    title = models.CharField(max_length=500, blank=True)
    source_url = models.URLField(max_length=1000, blank=True)
    source_document_name = models.CharField(max_length=255, blank=True)
    raw_text = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CODED,
    )
    coder = models.CharField(max_length=100, default='LLM assisted')
    proposed_payload = models.JSONField(default=dict, blank=True)
    linked_campaign = models.ForeignKey(
        Campaign,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='source_candidates',
    )
    linked_report = models.ForeignKey(
        Report,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='source_candidates',
    )
    linked_excluded = models.ForeignKey(
        ExcludedCampaign,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='source_candidates',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='submitted_candidates',
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='verified_candidates',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at', 'candidate_id']

    def __str__(self):
        return f'{self.candidate_id} ({self.target_type}) - {self.title or self.source_url}'


class DoubleCodingSet(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = 'in_progress', 'In Progress'
        SECONDARY_LOCKED = 'secondary_locked', 'Secondary Coding Finalized'
        JUDGE_REVIEW = 'judge_review', 'Judge Review'
        COMPLETE = 'complete', 'Complete'

    set_id = models.CharField(max_length=32, primary_key=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.IN_PROGRESS,
    )
    primary_coder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='double_sets_as_primary',
    )
    secondary_coder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='double_sets_as_secondary',
    )
    judge = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='double_sets_as_judge',
    )
    campaigns = models.ManyToManyField(Campaign, blank=True, related_name='double_coding_sets')
    reports = models.ManyToManyField(Report, blank=True, related_name='double_coding_sets')
    excluded_campaigns = models.ManyToManyField(
        ExcludedCampaign,
        blank=True,
        related_name='double_coding_sets',
    )
    secondary_submitted = models.BooleanField(default=False)
    average_agreement_rate = models.CharField(max_length=20, blank=True)
    llm_analysis_enabled = models.BooleanField(default=False)
    llm_summary_evidence = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at', 'set_id']

    def __str__(self):
        return f'{self.set_id} - {self.name} ({self.get_status_display()})'


class CodingComment(models.Model):
    campaign = models.ForeignKey(
        Campaign,
        blank=True,
        null=True,
        on_delete=models.CASCADE,
        related_name='coding_comments',
    )
    report = models.ForeignKey(
        Report,
        blank=True,
        null=True,
        on_delete=models.CASCADE,
        related_name='coding_comments',
    )
    excluded_campaign = models.ForeignKey(
        ExcludedCampaign,
        blank=True,
        null=True,
        on_delete=models.CASCADE,
        related_name='coding_comments',
    )
    double_coding_set = models.ForeignKey(
        DoubleCodingSet,
        blank=True,
        null=True,
        on_delete=models.CASCADE,
        related_name='comments',
    )
    judge = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='coding_comments',
    )
    author_role = models.CharField(max_length=64, blank=True)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        constraints = (
            models.CheckConstraint(
                condition=(
                    models.Q(
                        campaign__isnull=False,
                        report__isnull=True,
                        excluded_campaign__isnull=True,
                    )
                    | models.Q(
                        campaign__isnull=True,
                        report__isnull=False,
                        excluded_campaign__isnull=True,
                    )
                    | models.Q(
                        campaign__isnull=True,
                        report__isnull=True,
                        excluded_campaign__isnull=False,
                    )
                    | models.Q(
                        campaign__isnull=True,
                        report__isnull=True,
                        excluded_campaign__isnull=True,
                        double_coding_set__isnull=False,
                    )
                ),
                name='comment_has_one_coding_target',
            ),
        )

    def __str__(self):
        return f'Comment by {self.judge} at {self.created_at}'


class CodingAuditLog(models.Model):
    action = models.CharField(max_length=100)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='coding_audit_logs',
    )
    actor_username = models.CharField(max_length=150, blank=True)
    actor_role = models.CharField(max_length=64, blank=True)
    target_type = models.CharField(max_length=40, blank=True)
    target_id = models.CharField(max_length=64, blank=True)
    double_coding_set = models.ForeignKey(
        DoubleCodingSet,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='audit_logs',
    )
    summary = models.TextField()
    evidence_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [
            models.Index(fields=['action', '-created_at'], name='audit_action_created_idx'),
            models.Index(fields=['target_type', 'target_id'], name='audit_target_idx'),
        ]

    def __str__(self):
        return f'[{self.created_at}] {self.action} ({self.target_type}:{self.target_id})'
