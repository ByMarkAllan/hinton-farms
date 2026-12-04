# Email and launch acceptance

Install exact compatible @react-email/components and @react-email/render versions and commit lockfile before CI. Render all five categories and admin/customer variants; check escaped input, reply-to, plain text, logo, mobile, dark mode, Gmail, Outlook, Apple Mail. Use fresh unique test inquiries; verify database and actual inboxes. API acceptance is not delivery. HF-EMAIL-11 recovery and delivery events remain pending; design authenticated retry with idempotency and verified webhook before acceptance. No automatic replay of historical failures.

Launch: stage production with --skip-domain; verify health, inquiry flow, analytics, sitemap, robots and canonical. Promote only after acceptance. Verify public HTTPS, www 308, no noindex, assets and forms. Search Console and Bing require owner access; submit sitemap after promotion. Run performance and accessibility audits. Reservations deferred; existing interest page retained. Do not merge without approval.
