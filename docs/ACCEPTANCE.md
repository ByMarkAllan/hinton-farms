# HF-20 acceptance
Preview only. No merge or production without explicit approval.
- Build and typecheck; commit reviewed lockfile.
- Test all five inquiry categories, honeypot, invalid payload, duplicate, rate limits and anonymous RPC denial.
- Verify Resend domain and Zoho inbox; check delivery status in database.
- Review public content, authentic photography, legal policies, metadata, sitemap, accessibility and Lighthouse.
- Confirm preview noindex and deployment protection.
- No CAPTCHA or Cloudflare dependency. Limits: 3 accepted inquiries per email/hour, 60 per environment/hour; identical inquiry suppressed for 15 minutes. Limits may affect legitimate visitors during spikes. Review before release.
- HF-19 deferred.
