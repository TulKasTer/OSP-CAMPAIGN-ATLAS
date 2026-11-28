import csv
import io
import json
import xml.etree.ElementTree as ET
import zipfile

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import RequestFactory, TestCase
from django.utils import timezone

from .forms import DoubleCodingSetForm
from .models import (
    Campaign,
    Candidate,
    CodingAuditLog,
    CodingComment,
    DoubleCodingSet,
    ExcludedCampaign,
    Report,
)
from .roles import (
    ROLE_ADMIN,
    ROLE_GUEST,
    ROLE_JUDGE,
    ROLE_NAMES,
    ROLE_PRIMARY_CODER,
    ROLE_SECONDARY_CODER,
)
from .services.atlas_import import (
    default_campaigns_path,
    default_exclusion_log_path,
    default_reports_path,
)
from .services.source_extractor import extract_source_document, html_to_markdown


def _expected_dataset_counts() -> tuple[int, int, int]:
    campaigns = len(json.loads(default_campaigns_path().read_text(encoding="utf-8"))["campaigns"])
    reports = len(json.loads(default_reports_path().read_text(encoding="utf-8"))["reports"])
    excluded = len(json.loads(default_exclusion_log_path().read_text(encoding="utf-8"))["exclusion_log"])
    return campaigns, reports, excluded


class RoleGroupsTests(TestCase):
    def test_create_roles_creates_all_role_groups(self):
        call_command("create_roles", verbosity=0)

        self.assertEqual(
            set(Group.objects.values_list("name", flat=True)),
            set(ROLE_NAMES),
        )

    def test_role_permissions_match_workflow(self):
        call_command("create_roles", verbosity=0)

        primary = Group.objects.get(name=ROLE_PRIMARY_CODER)
        secondary = Group.objects.get(name=ROLE_SECONDARY_CODER)
        judge = Group.objects.get(name=ROLE_JUDGE)
        admin = Group.objects.get(name=ROLE_ADMIN)

        self.assertTrue(primary.permissions.filter(codename="add_campaign").exists())
        self.assertTrue(secondary.permissions.filter(codename="change_report").exists())
        self.assertTrue(judge.permissions.filter(codename="view_campaign").exists())
        self.assertFalse(judge.permissions.filter(codename="add_campaign").exists())
        self.assertTrue(admin.permissions.filter(codename="delete_campaign").exists())


class AuthenticationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="coder",
            password="strong-password-123",
        )

    def test_campaigns_are_public(self):
        response = self.client.get("/campaigns/")

        self.assertEqual(response.status_code, 200)

    def test_reports_are_public(self):
        self.assertEqual(self.client.get("/reports/").status_code, 200)

    def test_excluded_campaigns_route_has_a_database_table(self):
        self.assertEqual(self.client.get("/excluded_campaigns/").status_code, 200)

    def test_user_can_login_and_logout(self):
        self.assertTrue(
            self.client.login(username="coder", password="strong-password-123")
        )
        self.assertEqual(self.client.get("/campaigns/").status_code, 200)

        response = self.client.post("/accounts/logout/")

        self.assertRedirects(response, "/accounts/login/")
        self.assertEqual(self.client.get("/campaigns/").status_code, 200)

    def test_only_admin_role_can_add_users_in_admin(self):
        call_command("create_roles", verbosity=0)
        self.user.is_staff = True
        self.user.save(update_fields=("is_staff",))
        self.client.force_login(self.user)

        response = self.client.get("/admin/auth/user/add/")

        self.assertEqual(response.status_code, 403)

        self.user.groups.add(Group.objects.get(name=ROLE_ADMIN))
        response = self.client.get("/admin/auth/user/add/")

        self.assertEqual(response.status_code, 200)


class CodingWorkflowAdminTests(TestCase):
    def setUp(self):
        call_command("create_roles", verbosity=0)
        user_model = get_user_model()
        self.primary = user_model.objects.create_user("primary")
        self.secondary = user_model.objects.create_user("secondary", is_staff=True)
        self.judge = user_model.objects.create_user("judge", is_staff=True)
        self.primary.groups.add(Group.objects.get(name=ROLE_PRIMARY_CODER))
        self.secondary.groups.add(Group.objects.get(name=ROLE_SECONDARY_CODER))
        self.judge.groups.add(Group.objects.get(name=ROLE_JUDGE))
        self.assigned = Campaign.objects.create(
            campaign_id="assigned",
            campaign_name="Assigned campaign",
            publisher="Publisher",
            publisher_type="Vendor",
            publication_date=timezone.now().date(),
            case_source_type="Standalone campaign report",
            campaign_specificity="Single campaign",
            attack_classification="Pure BEC (Impersonation + Fraud)",
            targeting_evidence="Role-specific recipients",
            outcome="Partial",
            target="Finance",
            channels="Email",
            channel_transition="None (single channel throughout)",
            role_attacker="Attacker",
            role_impersonated="Executive",
            role_victim="Finance",
            request="Transfer funds",
            pretext="Invoice",
            timing="Invoice payment cycle",
            impact="Financial loss",
            information_website="https://example.com",
            coding_date=timezone.now(),
            coder="primary",
            license="Not specified in the source",
            primary_coder_user=self.primary,
            secondary_coder_user=self.secondary,
            coding_status=Campaign.CodingStatus.DOUBLE,
            secondary_coding={"target": "pending"},
        )
        self.unassigned = Campaign.objects.create(
            campaign_id="unassigned",
            campaign_name="Unassigned campaign",
            publisher="Publisher",
            publisher_type="Vendor",
            publication_date=timezone.now().date(),
            case_source_type="Standalone campaign report",
            campaign_specificity="Single campaign",
            attack_classification="Pure BEC (Impersonation + Fraud)",
            targeting_evidence="Role-specific recipients",
            outcome="Partial",
            target="Finance",
            channels="Email",
            channel_transition="None (single channel throughout)",
            role_attacker="Attacker",
            role_impersonated="Executive",
            role_victim="Finance",
            request="Transfer funds",
            pretext="Invoice",
            timing="Invoice payment cycle",
            impact="Financial loss",
            information_website="https://example.com",
            coding_date=timezone.now(),
            coder="primary",
            license="Not specified in the source",
        )

    def test_secondary_sees_only_assignments_and_only_secondary_form(self):
        campaign_admin = admin.site._registry[Campaign]
        request = RequestFactory().get("/admin/myapp/campaign/")
        request.user = self.secondary

        queryset = campaign_admin.get_queryset(request)

        self.assertEqual(list(queryset), [self.assigned])
        self.assertFalse(campaign_admin.has_add_permission(request))
        self.assertFalse(campaign_admin.has_delete_permission(request, self.assigned))
        self.assertIn("secondary_coding", campaign_admin.get_fields(request, self.assigned))
        self.assertNotIn("outcome", campaign_admin.get_fields(request, self.assigned))

    def test_judge_cannot_edit_campaigns(self):
        campaign_admin = admin.site._registry[Campaign]
        request = RequestFactory().get("/admin/myapp/campaign/")
        request.user = self.judge

        self.assertFalse(campaign_admin.has_change_permission(request, self.assigned))
        self.assertEqual(list(campaign_admin.get_queryset(request)), [self.assigned])

    def test_campaign_detail_uses_public_campaigns_route(self):
        response = self.client.get(f"/campaigns/{self.assigned.campaign_id}/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/campaigns/"')


class DashboardAndImportTests(TestCase):
    def test_dashboard_loads(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Import / Synchronize Main Datasets")
        self.assertContains(response, "myapp/css/atlas.css")
        self.assertContains(response, "myapp/js/atlas.js")

    def test_import_atlas_data_command_with_if_empty(self):
        exp_campaigns, exp_reports, exp_excluded = _expected_dataset_counts()
        call_command("import_atlas_data", verbosity=0)

        self.assertEqual(Campaign.objects.count(), exp_campaigns)
        self.assertEqual(Report.objects.count(), exp_reports)
        self.assertEqual(ExcludedCampaign.objects.count(), exp_excluded)

        # Remove one campaign and run --if-empty: non-empty table should not re-import
        Campaign.objects.filter(campaign_id="CMP-0001").delete()
        call_command("import_atlas_data", "--if-empty", verbosity=0)
        self.assertEqual(Campaign.objects.count(), exp_campaigns - 1)

        # Clear ExcludedCampaign only and run --if-empty: only empty table is seeded
        ExcludedCampaign.objects.all().delete()
        call_command("import_atlas_data", "--if-empty", verbosity=0)
        self.assertEqual(Campaign.objects.count(), exp_campaigns - 1)
        self.assertEqual(ExcludedCampaign.objects.count(), exp_excluded)

    def test_dashboard_import_button_endpoint_imports_main_datasets(self):
        exp_campaigns, exp_reports, exp_excluded = _expected_dataset_counts()
        response = self.client.post("/dashboard/import-datasets/", follow=True)

        self.assertRedirects(response, "/")
        self.assertEqual(Campaign.objects.count(), exp_campaigns)
        self.assertEqual(Report.objects.count(), exp_reports)
        self.assertEqual(ExcludedCampaign.objects.count(), exp_excluded)
        self.assertContains(
            response,
            f"{exp_campaigns} campaigns, {exp_reports} reports, and {exp_excluded} excluded campaigns.",
        )


def _create_workflow_users():
    call_command("create_roles", verbosity=0)
    user_model = get_user_model()
    users = {
        "primary": user_model.objects.create_user("primary_u", password="pw"),
        "secondary": user_model.objects.create_user("secondary_u", password="pw"),
        "judge": user_model.objects.create_user("judge_u", password="pw"),
        "admin": user_model.objects.create_user("admin_u", password="pw", is_staff=True),
    }
    users["primary"].groups.add(Group.objects.get(name=ROLE_PRIMARY_CODER))
    users["secondary"].groups.add(Group.objects.get(name=ROLE_SECONDARY_CODER))
    users["judge"].groups.add(Group.objects.get(name=ROLE_JUDGE))
    users["admin"].groups.add(Group.objects.get(name=ROLE_ADMIN))
    return users


def _sample_campaign_kwargs(campaign_id="CMP-9001", coder="Human coded", verification_status="verified"):
    return {
        "campaign_id": campaign_id,
        "campaign_name": f"Sample {campaign_id}",
        "publisher": "Proofpoint",
        "publisher_type": "Vendor",
        "publication_date": timezone.now().date(),
        "case_source_type": "Standalone campaign report",
        "campaign_specificity": "Single campaign",
        "attack_classification": "Pure BEC (Impersonation + Fraud)",
        "targeting_evidence": "Executive wire request",
        "outcome": "Partial",
        "target": "Finance team",
        "channels": "Email",
        "channel_transition": "None (single channel throughout)",
        "tactics": ["Display - name spoofing"],
        "role_attacker": "Attacker",
        "role_impersonated": "CEO",
        "role_victim": "CFO",
        "request": "Wire USD 10,000",
        "pretext": "Urgent acquisition",
        "persuasion_principles": ["Urgency", "Authority"],
        "timing": "Invoice payment cycle",
        "impact": "Attempted wire fraud",
        "information_website": "https://example.com/campaign",
        "coding_date": timezone.now(),
        "coder": coder,
        "license": "Not specified in the source",
        "agreement_rate": "N/A",
        "verification_status": verification_status,
    }


def _sample_report_kwargs(report_id="REP-9001", coder="Human coded", verification_status="verified"):
    return {
        "report_id": report_id,
        "report_name": f"Annual Report {report_id}",
        "report_type": "Annual",
        "period_report": "Annual",
        "report_year": 2025,
        "geographic_scope": "Global",
        "publisher": "FBI IC3",
        "publisher_type": "Government",
        "data_source": "Self-reported victims",
        "incident_counts": "1000",
        "financial_loss": "USD 1,000,000",
        "information_website": "https://example.com/report",
        "coding_date": timezone.now(),
        "coder": coder,
        "license": "Public domain / government work",
        "agreement_rate": "N/A",
        "verification_status": verification_status,
    }


def _sample_excluded_kwargs(excluded_id="EXC-9001", evaluator="Human coded", verification_status="verified"):
    return {
        "excluded_id": excluded_id,
        "campaign_name": f"Excluded {excluded_id}",
        "publisher": "Proofpoint",
        "information_website": "https://example.com/excluded",
        "rule_triggered": "Rule #1",
        "exclusion_reason": "Consumer scam out of scope",
        "exclusion_date": timezone.now(),
        "evaluator": evaluator,
        "verification_status": verification_status,
    }


class LLMCandidatesWorkflowTests(TestCase):
    def setUp(self):
        self.users = _create_workflow_users()
        self.cand_campaign = Campaign.objects.create(
            **_sample_campaign_kwargs(
                "CMP-LLM1",
                coder="LLM assisted",
                verification_status=Campaign.VerificationStatus.PENDING,
            )
        )
        self.cand_report = Report.objects.create(
            **_sample_report_kwargs(
                "REP-LLM1",
                coder="LLM assisted",
                verification_status=Report.VerificationStatus.PENDING,
            )
        )
        self.cand_excluded = ExcludedCampaign.objects.create(
            **_sample_excluded_kwargs(
                "EXC-LLM1",
                evaluator="LLM assisted",
                verification_status=Campaign.VerificationStatus.PENDING,
            )
        )
        self.cand_excluded_reject = ExcludedCampaign.objects.create(
            **_sample_excluded_kwargs(
                "EXC-LLM2",
                evaluator="LLM assisted",
                verification_status=Campaign.VerificationStatus.PENDING,
            )
        )

    def test_llm_assisted_hidden_from_main_tables_and_promoted_on_verification(self):
        # Not shown in main public lists while LLM assisted
        self.assertNotContains(self.client.get("/campaigns/"), "CMP-LLM1")
        self.assertNotContains(self.client.get("/reports/"), "REP-LLM1")
        self.assertNotContains(self.client.get("/excluded_campaigns/"), "EXC-LLM1")

        # Secondary & Judge forbidden from LLM candidate review
        for role_key in ("secondary", "judge"):
            self.client.force_login(self.users[role_key])
            self.assertEqual(self.client.get("/llm-candidates/campaigns/").status_code, 403)

        # Primary coder sees candidates and approves campaign
        self.client.force_login(self.users["primary"])
        self.assertContains(self.client.get("/llm-candidates/campaigns/"), "CMP-LLM1")
        self.assertContains(self.client.get("/llm-candidates/reports/"), "REP-LLM1")
        self.assertContains(self.client.get("/llm-candidates/excluded/"), "EXC-LLM1")

        resp = self.client.post(
            "/llm-candidates/campaigns/CMP-LLM1/",
            {"decision": "approve"},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.cand_campaign.refresh_from_db()
        self.assertEqual(self.cand_campaign.coder, "Human verified")
        self.assertEqual(self.cand_campaign.verification_status, Campaign.VerificationStatus.VERIFIED)
        self.assertContains(self.client.get("/campaigns/"), "CMP-LLM1")

        # Admin edits and approves Report candidate
        self.client.force_login(self.users["admin"])
        rep_resp = self.client.post(
            "/llm-candidates/reports/REP-LLM1/",
            {
                "decision": "edit_approve",
                "report_id": "REP-LLM1",
                "report_name": "Verified Edited Report 2025",
                "report_type": "Annual",
                "period_report": "Annual",
                "report_year": "2025",
                "geographic_scope": "Global",
                "publisher": "FBI IC3",
                "publisher_type": "Government",
                "data_source": "Self-reported victims",
                "incident_counts": "2000",
                "financial_loss": "USD 2,000,000",
                "information_website": "https://example.com/report",
                "coder": "LLM assisted",
                "license": "Public domain / government work",
                "note_on_ambiguity": "",
                "agreement_rate": "N/A",
            },
            follow=True,
        )
        self.assertEqual(rep_resp.status_code, 200)
        self.cand_report.refresh_from_db()
        self.assertEqual(self.cand_report.coder, "Human verified")
        self.assertEqual(self.cand_report.report_name, "Verified Edited Report 2025")
        self.assertContains(self.client.get("/reports/"), "REP-LLM1")

        # Approve EXC-LLM1 and Reject EXC-LLM2
        self.client.post("/llm-candidates/excluded/EXC-LLM1/", {"decision": "approve"}, follow=True)
        self.cand_excluded.refresh_from_db()
        self.assertEqual(self.cand_excluded.coder, "Human verified")
        self.assertEqual(self.cand_excluded.evaluator, "Human verified")
        self.assertContains(self.client.get("/excluded_campaigns/"), "EXC-LLM1")

        self.client.post("/llm-candidates/excluded/EXC-LLM2/", {"decision": "reject"}, follow=True)
        self.assertFalse(ExcludedCampaign.objects.filter(excluded_id="EXC-LLM2").exists())
        self.assertTrue(CodingAuditLog.objects.filter(action="llm_candidate_reject", target_id="EXC-LLM2").exists())
        self.assertNotContains(self.client.get("/excluded_campaigns/"), "EXC-LLM2")
        self.assertNotContains(self.client.get("/llm-candidates/excluded/"), "EXC-LLM2")

    def test_submit_source_for_llm_coding_creates_candidate(self):
        self.client.force_login(self.users["primary"])
        resp = self.client.post(
            "/llm-candidates/",
            {
                "target_type": "campaign",
                "title": "Proofpoint AiTM CFO Campaign",
                "source_url": "https://www.proofpoint.com/us/blog/example",
                "raw_text": "Threat actor used AiTM login redirect with urgent CEO request.",
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Candidate.objects.count(), 1)
        cand = Candidate.objects.first()
        self.assertEqual(cand.coder, "LLM assisted")
        self.assertIsNotNone(cand.linked_campaign)
        self.assertEqual(cand.linked_campaign.coder, "LLM assisted")
        self.assertEqual(cand.linked_campaign.verification_status, Campaign.VerificationStatus.PENDING)


class RoleBasedAccessWorkflowTests(TestCase):
    def setUp(self):
        self.users = _create_workflow_users()
        self.assigned = Campaign.objects.create(
            **_sample_campaign_kwargs("CMP-A1"),
            primary_coder_user=self.users["primary"],
            secondary_coder_user=self.users["secondary"],
            coding_status=Campaign.CodingStatus.DOUBLE,
        )
        self.other = Campaign.objects.create(**_sample_campaign_kwargs("CMP-A2"))
        self.double_set = DoubleCodingSet.objects.create(
            set_id="DCS-0001",
            name="Wave 1",
            primary_coder=self.users["primary"],
            secondary_coder=self.users["secondary"],
            judge=self.users["judge"],
            status=DoubleCodingSet.Status.IN_PROGRESS,
        )
        self.double_set.campaigns.add(self.assigned)

    def test_dashboard_tiers_and_dataset_permissions(self):
        self.assertContains(self.client.get("/"), "Basic Dashboard")
        # Public export allowed, anonymous import forbidden when users exist
        self.assertEqual(self.client.get("/datasets/export/?scope=all").status_code, 200)
        self.assertEqual(self.client.post("/dashboard/import-datasets/").status_code, 403)

        self.client.force_login(self.users["secondary"])
        self.assertContains(self.client.get("/"), "Advanced Dashboard")
        self.assertEqual(self.client.post("/dashboard/import-external/").status_code, 403)

        self.client.force_login(self.users["judge"])
        self.assertContains(self.client.get("/"), "Advanced Dashboard")
        self.assertEqual(self.client.post("/dashboard/import-external/").status_code, 403)

        self.client.force_login(self.users["primary"])
        self.assertContains(self.client.get("/"), "Complete Dashboard")

    def test_secondary_blind_coding_lock_unlock_and_exclusion_exception(self):
        self.client.force_login(self.users["secondary"])

        # Cannot create campaign/report from scratch, + New Campaign button not shown
        self.assertEqual(self.client.get("/campaigns/new/").status_code, 403)
        self.assertEqual(self.client.get("/reports/new/").status_code, 403)
        self.assertEqual(self.client.get("/excluded_campaigns/new/").status_code, 200)

        # Blind mode active: sees assigned CMP-A1 (only ID/Source/Agreement fields) but cannot see CMP-A2
        list_resp = self.client.get("/campaigns/")
        self.assertContains(list_resp, "CMP-A1")
        self.assertNotContains(list_resp, "CMP-A2")
        self.assertNotContains(list_resp, "+ New Campaign")
        self.assertNotContains(list_resp, "Executive wire request")
        self.assertEqual(self.client.get("/campaigns/CMP-A2/").status_code, 403)

        # Cannot submit set before coding and locking all assigned items
        early_submit = self.client.post("/secondary-coding/set/DCS-0001/submit/")
        self.assertEqual(early_submit.status_code, 400)

        # Secondary cannot finalize incomplete coding (missing required fields -> 400)
        incomplete_resp = self.client.post(
            "/secondary-coding/campaign/CMP-A1/",
            {"action": "finalize", "sec_campaign_name": "Only Name"},
        )
        self.assertEqual(incomplete_resp.status_code, 400)
        self.assigned.refresh_from_db()
        self.assertFalse(self.assigned.secondary_coding_locked)

        # Secondary codes and locks CMP-A1 completely
        post_data = {
            "action": "finalize",
            "sec_campaign_name": "Sample CMP-A1",
            "sec_publisher": "Proofpoint",
            "sec_publisher_type": "Vendor",
            "sec_publication_date": str(self.assigned.publication_date),
            "sec_case_source_type": "Standalone campaign report",
            "sec_campaign_specificity": "Single campaign",
            "sec_attack_classification": "Pure BEC (Impersonation + Fraud)",
            "sec_targeting_evidence": "Executive wire request",
            "sec_outcome": "Successful (funds/data/credentials/access obtained)",
            "sec_target": "Finance team",
            "sec_channels": "Email",
            "sec_channel_transition": "None (single channel throughout)",
            "sec_tactics": "Display - name spoofing",
            "sec_role_attacker": "Attacker",
            "sec_role_impersonated": "CEO",
            "sec_role_victim": "CFO",
            "sec_request": "Wire USD 10,000",
            "sec_pretext": "Urgent acquisition",
            "sec_persuasion_principles": "Urgency, Authority",
            "sec_timing": "Invoice payment cycle",
            "sec_impact": "Attempted wire fraud",
            "sec_license": "Not specified in the source",
        }
        self.client.post("/secondary-coding/campaign/CMP-A1/", post_data)
        self.client.post("/secondary-coding/set/DCS-0001/submit/")

        self.assigned.refresh_from_db()
        self.double_set.refresh_from_db()
        self.assertTrue(self.assigned.secondary_coding_locked)
        self.assertTrue(self.double_set.secondary_submitted)

        # General catalog rows unlocked after submission, though analytical details remain masked until Complete
        self.assertContains(self.client.get("/campaigns/"), "CMP-A2")
        # Locked item cannot be modified by secondary coder
        self.assertEqual(
            self.client.post("/secondary-coding/campaign/CMP-A1/", post_data).status_code,
            403,
        )

        # Primary coder CANNOT unlock secondary coding anymore (only Admin can)
        self.client.force_login(self.users["primary"])
        self.assertEqual(
            self.client.post("/secondary-coding/campaign/CMP-A1/", {"action": "unlock"}).status_code,
            403,
        )

        # Admin unlocks CMP-A1 -> secondary_submitted resets and Secondary Coder must re-code/exclude
        self.client.force_login(self.users["admin"])
        self.client.post("/secondary-coding/campaign/CMP-A1/", {"action": "unlock"})
        self.assigned.refresh_from_db()
        self.double_set.refresh_from_db()
        self.assertFalse(self.assigned.secondary_coding_locked)
        self.assertFalse(self.double_set.secondary_submitted)

        # Now Secondary coder logs an exclusion exception -> goes to candidate queue, NOT public Exclusion Log!
        self.client.force_login(self.users["secondary"])
        exc_resp = self.client.post(
            "/excluded_campaigns/new/?from_campaign=CMP-A1",
            {
                "excluded_id": "EXC-SEC1",
                "campaign_name": "Assigned campaign considered out of scope",
                "publisher": "Proofpoint",
                "information_website": "https://example.com/campaign",
                "rule_triggered": "Rule #1",
                "exclusion_reason": "No organizational target evidence",
                "evaluator": "secondary_u",
            },
            follow=True,
        )
        self.assertEqual(exc_resp.status_code, 200)
        sec_exc = ExcludedCampaign.objects.get(excluded_id="EXC-SEC1")
        self.assertEqual(sec_exc.verification_status, Campaign.VerificationStatus.PENDING)
        self.assertNotContains(self.client.get("/excluded_campaigns/"), "EXC-SEC1")
        self.assigned.refresh_from_db()
        self.assertTrue(self.assigned.secondary_coding_locked)
        self.assertEqual(
            self.assigned.secondary_coding.get("__proposed_table__"),
            "excluded_campaign",
        )

    def test_participants_and_admin_console_restrictions(self):
        self.client.force_login(self.users["primary"])
        self.assertEqual(self.client.get("/participants/").status_code, 200)
        self.assertEqual(self.client.get("/console/").status_code, 403)
        # Primary coder cannot promote to Admin
        self.assertEqual(
            self.client.post(
                "/participants/",
                {
                    "action": "set_role",
                    "user_id": self.users["judge"].pk,
                    "role_name": ROLE_ADMIN,
                },
            ).status_code,
            403,
        )

        self.client.force_login(self.users["admin"])
        self.assertEqual(self.client.get("/console/").status_code, 200)
        cmd_resp = self.client.post("/console/", {"command_name": "create_roles"})
        self.assertEqual(cmd_resp.status_code, 200)
        self.assertContains(cmd_resp, "Atlas roles created or updated.")


class AgreementAndDiffWorkflowTests(TestCase):
    def setUp(self):
        self.users = _create_workflow_users()
        self.campaign = Campaign.objects.create(**_sample_campaign_kwargs("CMP-AG1"))

    def test_diff_engine_comments_llm_analysis_dual_coded_and_complete_lock(self):
        # 1. Primary creates DoubleCodingSet
        self.client.force_login(self.users["primary"])
        self.client.post(
            "/agreement/",
            {
                "set_id": "DCS-100",
                "name": "Reliability Batch 1",
                "description": "Validation set",
                "primary_coder": self.users["primary"].pk,
                "secondary_coder": self.users["secondary"].pk,
                "judge": self.users["judge"].pk,
                "campaigns": [self.campaign.pk],
            },
        )
        double_set = DoubleCodingSet.objects.get(set_id="DCS-100")
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.coding_status, Campaign.CodingStatus.DOUBLE)

        # 2. Secondary coder completes & locks differing coding
        self.client.force_login(self.users["secondary"])
        sec_payload = {
            "action": "finalize",
            "sec_campaign_name": "Sample CMP-AG1",
            "sec_publisher": "Proofpoint",
            "sec_publisher_type": "Vendor",
            "sec_publication_date": str(self.campaign.publication_date),
            "sec_case_source_type": "Standalone campaign report",
            "sec_campaign_specificity": "Single campaign",
            "sec_attack_classification": "Pure BEC (Impersonation + Fraud)",
            "sec_targeting_evidence": "Executive wire request",
            "sec_outcome": "Thwarted / Prevented",  # Discrepancy!
            "sec_target": "Finance team",
            "sec_channels": "Email",
            "sec_channel_transition": "None (single channel throughout)",
            "sec_tactics": "Display - name spoofing",
            "sec_role_attacker": "Attacker",
            "sec_role_impersonated": "CEO",
            "sec_role_victim": "CFO",
            "sec_request": "Wire USD 10,000",
            "sec_pretext": "Urgent acquisition",
            "sec_persuasion_principles": "Urgency, Authority",
            "sec_timing": "Not specific",  # Discrepancy!
            "sec_impact": "Attempted wire fraud",
            "sec_license": "Not specified in the source",
        }
        self.client.post("/secondary-coding/campaign/CMP-AG1/", sec_payload)
        self.client.post("/secondary-coding/set/DCS-100/submit/")

        # Secondary cannot trigger LLM disagreement analysis
        self.assertEqual(
            self.client.post(
                "/agreement/diff/campaign/CMP-AG1/",
                {"action": "run_llm_analysis"},
            ).status_code,
            403,
        )

        # 3. Judge views Diff Engine & posts conflict comment
        self.client.force_login(self.users["judge"])
        diff_resp = self.client.get("/agreement/diff/campaign/CMP-AG1/")
        self.assertEqual(diff_resp.status_code, 200)
        self.assertContains(diff_resp, "Conflict")
        self.assertContains(diff_resp, "91%")  # 20 / 22 matched variables

        self.client.post(
            "/agreement/diff/campaign/CMP-AG1/",
            {
                "action": "add_comment",
                "comment_body": "Check narrative outcome section before resolving.",
            },
        )
        self.assertEqual(CodingComment.objects.filter(campaign=self.campaign).count(), 1)
        self.assertTrue(CodingAuditLog.objects.filter(action="agreement_comment").exists())

        # 4. Primary runs LLM disagreement analysis -> attached & logged
        self.client.force_login(self.users["primary"])
        self.client.post(
            "/agreement/diff/campaign/CMP-AG1/",
            {"action": "run_llm_analysis"},
        )
        self.campaign.refresh_from_db()
        self.assertIn("Discrepant Variables (2)", self.campaign.llm_agreement_analysis)
        self.assertTrue(CodingAuditLog.objects.filter(action="llm_disagreement_analysis").exists())

        # 5. Primary reaches agreement -> coder becomes Dual coded & agreement_rate saved
        agree_post = {"action": "reach_agreement"}
        for key, val in sec_payload.items():
            if key.startswith("sec_"):
                agree_post[f"agree_{key[4:]}"] = val
        agree_post["agree_outcome"] = "Thwarted / Prevented"
        self.client.post("/agreement/diff/campaign/CMP-AG1/", agree_post)

        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.coder, "Dual coded")
        self.assertEqual(self.campaign.agreement_rate, "91%")
        self.assertEqual(self.campaign.outcome, "Thwarted / Prevented")
        self.assertTrue(CodingAuditLog.objects.filter(action="agreement_reached").exists())

        # 6. Mark set Complete -> locked for Primary, reopenable only by Admin
        self.client.post("/agreement/sets/DCS-100/", {"action": "complete_set"})
        double_set.refresh_from_db()
        self.assertEqual(double_set.status, DoubleCodingSet.Status.COMPLETE)
        self.assertEqual(self.client.get("/agreement/sets/DCS-100/edit/").status_code, 403)

        self.client.force_login(self.users["admin"])
        self.client.post("/agreement/sets/DCS-100/", {"action": "reopen_set"})
        double_set.refresh_from_db()
        self.assertEqual(double_set.status, DoubleCodingSet.Status.JUDGE_REVIEW)

    def test_excluded_campaign_agreement_updates_evaluator_to_dual_coded(self):
        exc = ExcludedCampaign.objects.create(
            **_sample_excluded_kwargs("EXC-AG1", evaluator="Human coded"),
            primary_coder_user=self.users["primary"],
            secondary_coder_user=self.users["secondary"],
            coding_status=Campaign.CodingStatus.DOUBLE,
        )
        self.client.force_login(self.users["secondary"])
        self.client.post(
            "/secondary-coding/excluded_campaign/EXC-AG1/",
            {
                "action": "finalize",
                "sec_campaign_name": "Excluded EXC-AG1",
                "sec_publisher": "Proofpoint",
                "sec_rule_triggered": "Rule #1",
                "sec_exclusion_reason": "Consumer scam out of scope",
                "sec_information_website": "https://example.com/excluded",
            },
        )
        self.client.force_login(self.users["primary"])
        self.client.post(
            "/agreement/diff/excluded_campaign/EXC-AG1/",
            {
                "action": "reach_agreement",
                "agree_campaign_name": "Excluded EXC-AG1",
                "agree_publisher": "Proofpoint",
                "agree_rule_triggered": "Rule #1",
                "agree_exclusion_reason": "Consumer scam out of scope",
                "agree_information_website": "https://example.com/excluded",
            },
        )
        exc.refresh_from_db()
        self.assertEqual(exc.evaluator, "Dual coded")
        self.assertEqual(exc.agreement_rate, "100%")



class PatternsAndDownloadTests(TestCase):
    def test_patterns_render_on_pages_and_download_formats(self):
        exp_campaigns, exp_reports, exp_excluded = _expected_dataset_counts()
        call_command("import_atlas_data", verbosity=0)

        self.assertContains(self.client.get("/"), "Global Atlas Patterns Summary")
        self.assertContains(self.client.get("/campaigns/"), "Campaigns Table Patterns")
        self.assertContains(self.client.get("/reports/"), "Reports Table Patterns")
        self.assertContains(self.client.get("/excluded_campaigns/"), "Excluded Campaigns Patterns")

        json_resp = self.client.get("/patterns/download/?scope=all&format=json")
        self.assertEqual(json_resp.status_code, 200)
        parsed = json.loads(json_resp.content.decode("utf-8"))
        self.assertEqual(parsed["campaigns"]["total"], exp_campaigns)
        self.assertEqual(parsed["reports"]["total"], exp_reports)
        self.assertEqual(parsed["excluded_campaigns"]["total"], exp_excluded)

        md_resp = self.client.get("/patterns/download/?scope=all&format=md")
        self.assertEqual(md_resp.status_code, 200)
        self.assertIn("# OSP Campaign Atlas", md_resp.content.decode("utf-8"))


class QARefinementsAndNewFeaturesTests(TestCase):
    def setUp(self):
        self.users = _create_workflow_users()

    def test_categorical_other_specify_and_multi_taxonomy_custom_entries(self):
        self.client.force_login(self.users["primary"])
        post_data = {
            "campaign_id": "CMP-CAT1",
            "campaign_name": "Custom Categorical Campaign",
            "publisher": "Other (specify)",
            "publisher_other": "Regional CERT",
            "publisher_type": "Vendor",
            "publication_date": "2026-03-10",
            "case_source_type": "Standalone campaign report",
            "campaign_specificity": "Single campaign",
            "attack_classification": "Pure BEC (Impersonation + Fraud)",
            "targeting_evidence": "Directed payroll spearphish",
            "outcome": "Successful (funds/data/credentials/access obtained)",
            "target": "Payroll Department",
            "channels": "Email",
            "channel_transition": "None (single channel throughout)",
            "tactics": ["Display - name spoofing"],
            "tactics_other": ["QR quishing payload", "Callback decoy"],
            "role_attacker": "Threat Actor",
            "role_impersonated": "HR Director",
            "role_victim": "Payroll Analyst",
            "request": "Update direct deposit bank account",
            "pretext": "Personal bank migration",
            "persuasion_principles": ["Urgency"],
            "persuasion_principles_other": ["Compliance fear"],
            "timing": "Pre-payroll cutoff",
            "impact": "Diverted salary payout",
            "information_website": "https://example.org/cert-case",
            "coder": "Human coded",
            "license": "Not specified in the source",
            "note_on_ambiguity": "",
            "agreement_rate": "N/A",
        }
        resp = self.client.post("/campaigns/new/", post_data, follow=True)
        self.assertEqual(resp.status_code, 200)
        cmp_obj = Campaign.objects.get(campaign_id="CMP-CAT1")
        self.assertEqual(cmp_obj.publisher, "Other (specify) - Regional CERT")
        self.assertEqual(
            cmp_obj.tactics,
            [
                "Display - name spoofing",
                "Other (specify) - QR quishing payload",
                "Other (specify) - Callback decoy",
            ],
        )
        self.assertEqual(
            cmp_obj.persuasion_principles,
            ["Urgency", "Other (specify) - Compliance fear"],
        )

    def test_dual_coded_immutability_and_admin_unlock_toggle(self):
        dual_cmp = Campaign.objects.create(**_sample_campaign_kwargs("CMP-DUAL1", coder="Dual coded"))

        # Primary coder blocked from editing or deleting Dual coded record
        self.client.force_login(self.users["primary"])
        self.assertEqual(self.client.get("/campaigns/CMP-DUAL1/edit/").status_code, 403)
        self.assertEqual(self.client.post("/campaigns/CMP-DUAL1/delete/").status_code, 403)
        # Non-admin cannot toggle lock
        self.assertEqual(
            self.client.post("/records/campaign/CMP-DUAL1/toggle-lock/").status_code,
            403,
        )

        # Even Admin respects immutability until explicitly unlocked
        self.client.force_login(self.users["admin"])
        self.assertEqual(self.client.get("/campaigns/CMP-DUAL1/edit/").status_code, 403)

        # Admin unlocks Dual coded record
        unlock_resp = self.client.post("/records/campaign/CMP-DUAL1/toggle-lock/", follow=True)
        self.assertEqual(unlock_resp.status_code, 200)
        dual_cmp.refresh_from_db()
        self.assertTrue(dual_cmp.admin_unlocked)
        self.assertEqual(self.client.get("/campaigns/CMP-DUAL1/edit/").status_code, 200)

        # Re-lock restores immutability
        self.client.post("/records/campaign/CMP-DUAL1/toggle-lock/")
        dual_cmp.refresh_from_db()
        self.assertFalse(dual_cmp.admin_unlocked)
        self.assertEqual(self.client.get("/campaigns/CMP-DUAL1/edit/").status_code, 403)

    def test_double_coding_set_distinct_roles_and_primary_self_only(self):
        c = Campaign.objects.create(**_sample_campaign_kwargs("CMP-SET1"))
        # Same user cannot hold two roles
        form_dup = DoubleCodingSetForm(
            data={
                "set_id": "DCS-DUP",
                "name": "Duplicate Role Set",
                "primary_coder": self.users["primary"].pk,
                "secondary_coder": self.users["primary"].pk,
                "judge": self.users["judge"].pk,
                "campaigns": [c.pk],
            },
            current_user=self.users["admin"],
        )
        self.assertFalse(form_dup.is_valid())

        # Primary coder queryset locked to current_user and rejects choosing another primary_coder
        form_primary = DoubleCodingSetForm(
            data={
                "set_id": "DCS-OTHER",
                "name": "Spoofed Primary",
                "primary_coder": self.users["admin"].pk,
                "secondary_coder": self.users["secondary"].pk,
                "judge": self.users["judge"].pk,
                "campaigns": [c.pk],
            },
            current_user=self.users["primary"],
        )
        self.assertEqual(
            list(form_primary.fields["primary_coder"].queryset.values_list("pk", flat=True)),
            [self.users["primary"].pk],
        )
        self.assertFalse(form_primary.is_valid())

    def test_primary_blocked_from_secondary_coding_roles_and_premature_agreement(self):
        cmp_item = Campaign.objects.create(
            **_sample_campaign_kwargs("CMP-PRE1"),
            primary_coder_user=self.users["primary"],
            secondary_coder_user=self.users["secondary"],
            coding_status=Campaign.CodingStatus.DOUBLE,
        )
        self.client.force_login(self.users["primary"])
        # Primary cannot open blind secondary coding
        self.assertEqual(
            self.client.get("/secondary-coding/campaign/CMP-PRE1/").status_code,
            403,
        )
        # Primary cannot change user roles or toggle active in Participants
        self.assertEqual(
            self.client.post(
                "/participants/",
                {
                    "action": "set_role",
                    "user_id": self.users["secondary"].pk,
                    "role_name": ROLE_JUDGE,
                },
            ).status_code,
            403,
        )
        # Primary cannot declare Dual coded agreement before Secondary locks coding
        self.assertEqual(
            self.client.post(
                "/agreement/diff/campaign/CMP-PRE1/",
                {"action": "reach_agreement", "agree_outcome": "Partial"},
            ).status_code,
            400,
        )

    def test_table_disagreement_resolution_moves_campaign_to_excluded(self):
        cmp_disputed = Campaign.objects.create(
            **_sample_campaign_kwargs("CMP-TD1"),
            primary_coder_user=self.users["primary"],
            secondary_coder_user=self.users["secondary"],
            coding_status=Campaign.CodingStatus.DOUBLE,
        )
        double_set = DoubleCodingSet.objects.create(
            set_id="DCS-TD1",
            name="Table Disagreement Batch",
            primary_coder=self.users["primary"],
            secondary_coder=self.users["secondary"],
            judge=self.users["judge"],
            status=DoubleCodingSet.Status.IN_PROGRESS,
        )
        double_set.campaigns.add(cmp_disputed)

        # Secondary proposes exclusion instead of campaign
        self.client.force_login(self.users["secondary"])
        self.client.post(
            "/excluded_campaigns/new/?from_campaign=CMP-TD1",
            {
                "excluded_id": "EXC-TD1",
                "campaign_name": "Disputed Campaign",
                "publisher": "Proofpoint",
                "information_website": "https://example.com/disputed",
                "rule_triggered": "Rule #3",
                "exclusion_reason": "General threat landscape without isolated target.",
                "evaluator": "secondary_u",
            },
        )

        self.client.force_login(self.users["primary"])
        diff_resp = self.client.get("/agreement/diff/campaign/CMP-TD1/")
        self.assertEqual(diff_resp.status_code, 200)
        self.assertContains(diff_resp, "Table Classification Disagreement Detected")

        res_resp = self.client.post(
            "/agreement/diff/campaign/CMP-TD1/",
            {
                "action": "resolve_to_excluded",
                "exclude_rule": "Rule #3",
                "exclude_reason": "Agreed upon after review: generalized landscape.",
            },
            follow=True,
        )
        self.assertEqual(res_resp.status_code, 200)
        cmp_disputed.refresh_from_db()
        self.assertEqual(cmp_disputed.verification_status, Campaign.VerificationStatus.REJECTED)
        self.assertNotContains(self.client.get("/campaigns/"), "CMP-TD1")
        exc = ExcludedCampaign.objects.get(excluded_id="EXC-TD1")
        self.assertEqual(exc.evaluator, "Dual coded")
        self.assertEqual(exc.verification_status, Campaign.VerificationStatus.VERIFIED)
        self.assertContains(self.client.get("/excluded_campaigns/"), "EXC-TD1")

    def test_admin_user_disable_guest_role_llm_status_and_log_partitioning(self):
        # Non-admin blocked from /llm-service-status/
        for key in ("primary", "secondary", "judge"):
            self.client.force_login(self.users[key])
            self.assertEqual(self.client.get("/llm-service-status/").status_code, 403)

        self.client.force_login(self.users["admin"])
        status_resp = self.client.get("/llm-service-status/")
        self.assertEqual(status_resp.status_code, 200)
        self.assertContains(status_resp, "LLM Service Status")

        # Execute admin console command and verify it does NOT pollute Agreement Logs
        self.client.post("/console/", {"command_name": "check"})
        self.assertTrue(CodingAuditLog.objects.filter(action="admin_command_executed").exists())
        ag_resp = self.client.get("/agreement/")
        self.assertNotContains(ag_resp, "admin_command_executed")
        self.assertNotContains(ag_resp, "Admin executed management command")

        # Admin changes judge role to Guest and disables secondary account
        self.client.post(
            "/participants/",
            {"action": "set_role", "user_id": self.users["judge"].pk, "role_name": ROLE_GUEST},
        )
        self.assertEqual(list(self.users["judge"].groups.values_list("name", flat=True)), [ROLE_GUEST])

        self.client.post(
            "/participants/",
            {"action": "toggle_active", "user_id": self.users["secondary"].pk},
        )
        self.users["secondary"].refresh_from_db()
        self.assertFalse(self.users["secondary"].is_active)

    def test_llm_gates_auto_exclude_pdf_and_markdown_normalization(self):
        md, extractor = html_to_markdown(
            "<html><head><title>Test</title></head><body>"
            "<nav>Menu</nav><h1>Title</h1><p>Body with <strong>bold</strong> text.</p>"
            "<script>alert(1)</script></body></html>"
        )
        self.assertIn("# Title", md)
        self.assertIn("**bold**", md)
        self.assertNotIn("alert(1)", md)
        self.assertTrue(extractor)

        # Synthetic minimal PDF payload containing readable text literal
        minimal_pdf = b"%PDF-1.4\n1 0 obj\n(Proofpoint AiTM CFO spearphishing incident) Tj\nendobj\n%%EOF"
        extracted = extract_source_document(filename="incident.pdf", file_bytes=minimal_pdf)
        self.assertIn("Proofpoint", extracted.markdown_text)

        # Submitting generalized threat landscape as 'campaign' routes to ExcludedCampaign candidate
        self.client.force_login(self.users["primary"])
        uploaded_pdf = SimpleUploadedFile(
            "annual_landscape.pdf",
            b"%PDF-1.4\n(2025 Annual Threat Landscape Report covering general trends across multiple industries.) Tj\n%%EOF",
            content_type="application/pdf",
        )
        resp = self.client.post(
            "/llm-candidates/",
            {
                "target_type": "campaign",
                "title": "2025 General Threat Landscape Review",
                "source_document": uploaded_pdf,
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        cand = Candidate.objects.latest("created_at")
        self.assertEqual(cand.target_type, "excluded_campaign")
        self.assertIsNotNone(cand.linked_excluded)
        self.assertEqual(cand.linked_excluded.evaluator, "LLM assisted")
        self.assertEqual(cand.linked_excluded.rule_triggered, "Rule #3")
        self.assertEqual(cand.linked_excluded.verification_status, Campaign.VerificationStatus.PENDING)
        # Never present in verified main Exclusion Log before verification
        self.assertNotContains(self.client.get("/excluded_campaigns/"), cand.linked_excluded.excluded_id)

    def test_pagination_filters_and_ajax_partials_on_all_tables(self):
        for idx in range(1, 20):
            Campaign.objects.create(**_sample_campaign_kwargs(f"CMP-P{idx:03d}"))
        for idx in range(1, 18):
            Report.objects.create(**_sample_report_kwargs(f"REP-P{idx:03d}"))
        for idx in range(1, 18):
            ExcludedCampaign.objects.create(**_sample_excluded_kwargs(f"EXC-P{idx:03d}"))

        # Pagination works and page 2 renders different slice
        p1 = self.client.get("/campaigns/?per_page=15&page=1")
        p2 = self.client.get("/campaigns/?per_page=15&page=2")
        self.assertEqual(p1.status_code, 200)
        self.assertEqual(p2.status_code, 200)
        self.assertContains(p1, "CMP-P001")
        self.assertContains(p2, "CMP-P016")

        partial_p2 = self.client.get(
            "/campaigns/?per_page=15&page=2&partial=1",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(partial_p2.status_code, 200)
        self.assertNotContains(partial_p2, "<!doctype html>")
        self.assertContains(partial_p2, "CMP-P016")

        # AJAX partial response returns fragment without full <nav> shell
        for url in (
            "/campaigns/?q=CMP-P005&partial=1",
            "/reports/?q=REP-P005&partial=1",
            "/excluded_campaigns/?q=EXC-P005&partial=1",
        ):
            ajax_resp = self.client.get(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
            self.assertEqual(ajax_resp.status_code, 200)
            self.assertNotContains(ajax_resp, "<!doctype html>")
            self.assertContains(ajax_resp, url.split("q=")[1].split("&")[0])


class UnifiedDatasetExportTests(TestCase):
    def setUp(self):
        self.users = _create_workflow_users()
        user_model = get_user_model()
        self.guest = user_model.objects.create_user("guest_u", password="pw")
        self.guest.groups.add(Group.objects.get(name=ROLE_GUEST))

        self.campaign = Campaign.objects.create(**_sample_campaign_kwargs("CMP-EXP1"))
        self.report = Report.objects.create(**_sample_report_kwargs("REP-EXP1"))
        self.excluded = ExcludedCampaign.objects.create(**_sample_excluded_kwargs("EXC-EXP1"))
        self.pending_campaign = Campaign.objects.create(
            **_sample_campaign_kwargs(
                "CMP-EXPPEND",
                coder="LLM assisted",
                verification_status=Campaign.VerificationStatus.PENDING,
            )
        )

    def test_unified_export_rbac_and_dashboard_visibility(self):
        # Anonymous user redirected to login and does not see unified export section
        self.assertEqual(self.client.get("/datasets/export-unified/?format=xlsx").status_code, 302)
        self.assertNotContains(self.client.get("/"), "Download All Datasets in One Document")

        # Secondary, Judge, and Guest are forbidden (403) and do not see Dashboard controls
        for denied_user in (self.users["secondary"], self.users["judge"], self.guest):
            self.client.force_login(denied_user)
            self.assertEqual(
                self.client.get("/datasets/export-unified/?format=xlsx").status_code,
                403,
            )
            self.assertNotContains(self.client.get("/"), "Download All Datasets in One Document")

        # Primary coder and Admin see the Dashboard panel and can download
        for allowed_user in (self.users["primary"], self.users["admin"]):
            self.client.force_login(allowed_user)
            dash = self.client.get("/")
            self.assertEqual(dash.status_code, 200)
            self.assertContains(dash, "Download All Datasets in One Document")
            self.assertContains(dash, "/datasets/export-unified/")

    def test_unified_export_all_supported_formats_and_include_candidates(self):
        self.client.force_login(self.users["primary"])

        # Unsupported format returns 400
        self.assertEqual(self.client.get("/datasets/export-unified/?format=exe").status_code, 400)

        # 1. XLSX (multi-sheet OOXML workbook)
        xlsx_resp = self.client.get("/datasets/export-unified/?format=xlsx")
        self.assertEqual(xlsx_resp.status_code, 200)
        self.assertIn(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            xlsx_resp["Content-Type"],
        )
        self.assertIn(".xlsx", xlsx_resp["Content-Disposition"])
        with zipfile.ZipFile(io.BytesIO(xlsx_resp.content)) as zf:
            names = set(zf.namelist())
            self.assertTrue(
                {
                    "[Content_Types].xml",
                    "_rels/.rels",
                    "xl/workbook.xml",
                    "xl/_rels/workbook.xml.rels",
                    "xl/styles.xml",
                    "xl/worksheets/sheet1.xml",
                    "xl/worksheets/sheet2.xml",
                    "xl/worksheets/sheet3.xml",
                    "xl/worksheets/sheet4.xml",
                }.issubset(names)
            )
            for member in names:
                ET.fromstring(zf.read(member))
            wb_xml = zf.read("xl/workbook.xml").decode("utf-8")
            for sheet_name in ("Summary", "Campaigns", "Reports", "Exclusion_Log"):
                self.assertIn(sheet_name, wb_xml)
            self.assertIn("CMP-EXP1", zf.read("xl/worksheets/sheet2.xml").decode("utf-8"))
            self.assertNotIn("CMP-EXPPEND", zf.read("xl/worksheets/sheet2.xml").decode("utf-8"))
            self.assertIn("REP-EXP1", zf.read("xl/worksheets/sheet3.xml").decode("utf-8"))
            self.assertIn("EXC-EXP1", zf.read("xl/worksheets/sheet4.xml").decode("utf-8"))

        # 2. CSV (single unified UTF-8 BOM file)
        csv_resp = self.client.get("/datasets/export-unified/?format=csv")
        self.assertEqual(csv_resp.status_code, 200)
        csv_text = csv_resp.content.decode("utf-8-sig")
        csv_rows = list(csv.DictReader(io.StringIO(csv_text)))
        self.assertEqual({r["dataset_type"] for r in csv_rows}, {"campaign", "report", "exclusion_log"})
        self.assertEqual({r["record_id"] for r in csv_rows}, {"CMP-EXP1", "REP-EXP1", "EXC-EXP1"})

        # 3. TSV (tab-separated unified table)
        tsv_resp = self.client.get("/datasets/export-unified/?format=tsv")
        self.assertEqual(tsv_resp.status_code, 200)
        tsv_rows = list(csv.DictReader(io.StringIO(tsv_resp.content.decode("utf-8")), delimiter="\t"))
        self.assertEqual({r["record_id"] for r in tsv_rows}, {"CMP-EXP1", "REP-EXP1", "EXC-EXP1"})

        # 4. JSON (structured bundle with metadata) + include_candidates=1 check
        json_resp = self.client.get("/datasets/export-unified/?format=json&include_candidates=1")
        self.assertEqual(json_resp.status_code, 200)
        parsed_json = json.loads(json_resp.content.decode("utf-8"))
        self.assertTrue(parsed_json["export_metadata"]["include_candidates"])
        self.assertEqual(
            {c["campaign_id"] for c in parsed_json["campaigns"]},
            {"CMP-EXP1", "CMP-EXPPEND"},
        )
        self.assertEqual([r["report_id"] for r in parsed_json["reports"]], ["REP-EXP1"])
        self.assertEqual([e["excluded_id"] for e in parsed_json["exclusion_log"]], ["EXC-EXP1"])

        # 5. JSONL (NDJSON)
        jsonl_resp = self.client.get("/datasets/export-unified/?format=jsonl")
        self.assertEqual(jsonl_resp.status_code, 200)
        jsonl_records = [json.loads(line) for line in jsonl_resp.content.decode("utf-8").splitlines() if line.strip()]
        self.assertEqual(len(jsonl_records), 3)
        self.assertEqual({r["dataset_type"] for r in jsonl_records}, {"campaign", "report", "exclusion_log"})

        # 6. XML
        xml_resp = self.client.get("/datasets/export-unified/?format=xml")
        self.assertEqual(xml_resp.status_code, 200)
        xml_root = ET.fromstring(xml_resp.content)
        self.assertEqual(xml_root.tag, "osp_campaign_atlas_export")
        self.assertIsNotNone(xml_root.find("campaigns/campaign"))
        self.assertIsNotNone(xml_root.find("reports/report"))
        self.assertIsNotNone(xml_root.find("exclusion_log/excluded_campaign"))

        # 7. YAML
        yaml_resp = self.client.get("/datasets/export-unified/?format=yaml")
        self.assertEqual(yaml_resp.status_code, 200)
        yaml_text = yaml_resp.content.decode("utf-8")
        self.assertIn("CMP-EXP1", yaml_text)
        self.assertIn("REP-EXP1", yaml_text)
        self.assertIn("EXC-EXP1", yaml_text)

        # 8. Markdown
        md_resp = self.client.get("/datasets/export-unified/?format=md")
        self.assertEqual(md_resp.status_code, 200)
        md_text = md_resp.content.decode("utf-8")
        self.assertIn("# OSP Campaign Atlas — Consolidated Datasets Export", md_text)
        self.assertIn("CMP-EXP1", md_text)
        self.assertIn("REP-EXP1", md_text)
        self.assertIn("EXC-EXP1", md_text)

        # Audit log recorded and partitioned away from Agreement dashboard
        self.assertTrue(CodingAuditLog.objects.filter(action="dataset_unified_exported").exists())
        self.client.force_login(self.users["admin"])
        self.assertNotContains(self.client.get("/agreement/"), "dataset_unified_exported")


class CanonicalAnalysisDashboardTests(TestCase):
    def setUp(self):
        self.users = _create_workflow_users()
        user_model = get_user_model()
        self.guest = user_model.objects.create_user("guest_can", password="pw")
        self.guest.groups.add(Group.objects.get(name=ROLE_GUEST))

    def test_dashboard_displays_canonical_templates_figures_and_links(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Canonical Templates &amp; 5-Variable Signature Analysis")
        self.assertContains(resp, "30 / 69 (43.5%)")
        self.assertContains(resp, "39 / 69 (56.5%)")
        for tid in ("T1", "T2", "T3", "T4", "T5", "T6"):
            self.assertContains(resp, f"/canonical-templates/{tid}/")
        self.assertContains(resp, "/canonical-analysis/outliers/")
        self.assertContains(resp, "/canonical-analysis/figures/fig1_attack_classifications.svg/")
        self.assertContains(resp, "/canonical-analysis/figures/fig2_tactics_persuasion_exploded.svg/")
        self.assertContains(resp, "/canonical-analysis/figures/fig3_canonical_templates_coverage.svg/")
        self.assertContains(resp, "RQ1: Persuasion Principles by Attack Classification")
        self.assertContains(resp, "RQ2: Tactic Co-occurrence Within a Single Campaign")
        self.assertContains(resp, "63 / 69 (91.3%)")
        # Anonymous user cannot trigger pipeline re-run button
        self.assertNotContains(resp, "Re-run Canonical Analysis")

    def test_canonical_template_detail_outliers_figures_and_downloads(self):
        for tid in ("T1", "T2", "T3", "T4", "T5", "T6"):
            detail_resp = self.client.get(f"/canonical-templates/{tid}/")
            self.assertEqual(detail_resp.status_code, 200)
            self.assertContains(detail_resp, f"Canonical Template {tid}")
            dl_tpl = self.client.get(f"/canonical-analysis/download/template_{tid}/")
            self.assertEqual(dl_tpl.status_code, 200)
            self.assertIn(f"{tid}_", dl_tpl["Content-Disposition"])

        self.assertEqual(self.client.get("/canonical-templates/T99/").status_code, 404)
        self.assertEqual(self.client.get("/canonical-templates/invalid/").status_code, 404)

        outliers_resp = self.client.get("/canonical-analysis/outliers/")
        self.assertEqual(outliers_resp.status_code, 200)
        self.assertContains(outliers_resp, "Near-Miss Recurrent Variants (n = 2")
        self.assertContains(outliers_resp, "CMP-0049, CMP-0051")
        self.assertContains(outliers_resp, "Minimum Threshold Definition for Canonical Templates")

        fig_resp = self.client.get("/canonical-analysis/figures/fig3_canonical_templates_coverage.svg/")
        self.assertEqual(fig_resp.status_code, 200)
        self.assertIn("image/svg+xml", fig_resp["Content-Type"])
        ET.fromstring(fig_resp.content)
        self.assertEqual(self.client.get("/canonical-analysis/figures/nonexistent.svg/").status_code, 404)

        for key in (
            "signatures_homologated_csv",
            "rq1_persuasion_csv",
            "rq2_tactics_csv",
            "decision_log_md",
            "summary_json",
            "frozen_csv",
        ):
            dl_resp = self.client.get(f"/canonical-analysis/download/{key}/")
            self.assertEqual(dl_resp.status_code, 200)
            if key == "summary_json":
                summary_payload = json.loads(dl_resp.content.decode("utf-8"))
                self.assertEqual(summary_payload["frozen_dataset"], "data/dataset_v1_FROZEN.csv")
                self.assertEqual(summary_payload["rq2_multi_tactic_campaigns"], 63)
                self.assertEqual(len(summary_payload["rq1_persuasion_by_classification"]), 10)
        self.assertEqual(self.client.get("/canonical-analysis/download/bad_key/").status_code, 404)

    def test_canonical_pipeline_rerun_rbac_and_secondary_blind_isolation(self):
        # Anonymous redirected to login
        self.assertEqual(self.client.post("/dashboard/canonical-analysis/run/").status_code, 302)

        # Secondary, Judge, and Guest forbidden (403)
        for denied in (self.users["secondary"], self.users["judge"], self.guest):
            self.client.force_login(denied)
            self.assertEqual(self.client.post("/dashboard/canonical-analysis/run/").status_code, 403)

        # Primary coder and Admin allowed and create audit log partitioned from Agreement
        for allowed in (self.users["primary"], self.users["admin"]):
            self.client.force_login(allowed)
            self.assertContains(self.client.get("/"), "Re-run Canonical Analysis")
            run_resp = self.client.post("/dashboard/canonical-analysis/run/", follow=True)
            self.assertEqual(run_resp.status_code, 200)
            self.assertContains(run_resp, "Canonical template analysis updated: 6 templates")

        self.assertTrue(CodingAuditLog.objects.filter(action="canonical_analysis_executed").exists())
        self.client.force_login(self.users["admin"])
        self.assertNotContains(self.client.get("/agreement/"), "canonical_analysis_executed")

        # Secondary coder with incomplete set is blocked from canonical views in blind mode
        assigned = Campaign.objects.create(
            **_sample_campaign_kwargs("CMP-CANBLIND"),
            primary_coder_user=self.users["primary"],
            secondary_coder_user=self.users["secondary"],
            coding_status=Campaign.CodingStatus.DOUBLE,
        )
        ds = DoubleCodingSet.objects.create(
            set_id="DCS-CAN1",
            name="Canonical Blind Test",
            primary_coder=self.users["primary"],
            secondary_coder=self.users["secondary"],
            judge=self.users["judge"],
            status=DoubleCodingSet.Status.IN_PROGRESS,
        )
        ds.campaigns.add(assigned)

        self.client.force_login(self.users["secondary"])
        dash = self.client.get("/")
        self.assertNotContains(dash, "Canonical Templates &amp; 5-Variable Signature Analysis")
        self.assertEqual(self.client.get("/canonical-templates/T1/").status_code, 403)
        self.assertEqual(self.client.get("/canonical-analysis/outliers/").status_code, 403)
        self.assertEqual(
            self.client.get("/canonical-analysis/figures/fig1_attack_classifications.svg/").status_code,
            403,
        )
        self.assertEqual(self.client.get("/canonical-analysis/download/summary_json/").status_code, 403)



