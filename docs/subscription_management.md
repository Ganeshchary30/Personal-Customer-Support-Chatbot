# Subscription Management Guide

## Overview

This guide explains how to manage your subscription, including upgrading, downgrading, cancelling, and understanding billing cycles.

## Subscription Plans

### Starter Plan
- **Price:** $29/month (billed monthly) or $290/year (save 17%)
- **Users:** Up to 5
- **Storage:** 10 GB
- **API Calls:** 10,000/month
- **Support:** Email only (48-hour response SLA)

### Professional Plan
- **Price:** $99/month or $990/year
- **Users:** Up to 25
- **Storage:** 100 GB
- **API Calls:** 100,000/month
- **Support:** Email + Chat (8-hour response SLA)
- **Features:** Advanced analytics, custom integrations, SSO

### Enterprise Plan
- **Price:** Custom (contact sales)
- **Users:** Unlimited
- **Storage:** Unlimited
- **API Calls:** Unlimited
- **Support:** Dedicated account manager, 1-hour SLA, phone support
- **Features:** All Professional features + SLA guarantees, custom contracts, SAML SSO

## Upgrading Your Plan

To upgrade:
1. Go to **Settings → Billing → Subscription**.
2. Click **Upgrade Plan**.
3. Select your desired plan.
4. Confirm payment — you'll be charged the prorated difference immediately.

**Proration:** If you upgrade mid-cycle, you'll be charged only for the remaining days of the current billing period at the new rate.

## Downgrading Your Plan

To downgrade:
1. Go to **Settings → Billing → Subscription**.
2. Click **Change Plan** and select a lower tier.
3. The downgrade takes effect at the end of your current billing cycle.

**Important:** Downgrading may cause loss of access to features. Ensure your usage is within the limits of the new plan before downgrading.

## Cancelling Your Subscription

To cancel:
1. Navigate to **Settings → Billing → Cancel Subscription**.
2. Select a cancellation reason (optional but helpful).
3. Confirm cancellation.

**After Cancellation:**
- You retain access until the end of the paid billing period.
- Data is retained for 30 days post-cancellation, then permanently deleted.
- Export your data before cancelling.

## Billing Cycle and Invoices

- Billing occurs on the same date each month (or annually if annual plan).
- Invoices are emailed automatically and available in **Settings → Billing → Invoices**.
- Invoices include line items for base plan, add-ons, and any overages.

## Payment Methods

Accepted payment methods:
- Major credit/debit cards (Visa, Mastercard, AmEx, Discover)
- ACH bank transfer (US only, requires bank verification, 3-5 business days)
- Wire transfer (Enterprise plans, minimum $500)

Payment information is stored securely via our PCI-DSS Level 1 compliant payment processor (Stripe).

## Failed Payments

If a payment fails:
1. You'll receive an email notification immediately.
2. We retry automatically at days 3, 7, and 14.
3. After 3 failed retries, your account is downgraded to read-only mode.
4. After 30 days with no payment, the account is suspended.

To resolve: Update your payment method in **Settings → Billing → Payment Methods**.

## Refund Policy

- Monthly plans: Refunds available within 7 days of charge for new subscriptions only.
- Annual plans: Pro-rated refund available within 30 days of annual renewal.
- No refunds for overages or add-on charges.
- Contact billing@example.com to request a refund.
