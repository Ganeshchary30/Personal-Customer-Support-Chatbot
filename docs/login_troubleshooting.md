# Login Troubleshooting Guide

## Overview

This guide helps users resolve common login issues with our platform. Follow the steps below in order before contacting support.

## Common Login Issues

### Issue 1: Incorrect Username or Password

**Symptoms:** "Invalid credentials" error message displayed on login screen.

**Resolution Steps:**
1. Double-check that Caps Lock is not enabled.
2. Verify you are using the correct email address associated with your account.
3. If you have multiple accounts, ensure you are using credentials for the right account.
4. Use the "Forgot Password" link to initiate a password reset.
5. Check your email's spam/junk folder for the reset email.

### Issue 2: Account Locked After Multiple Failed Attempts

**Symptoms:** Message reads "Account temporarily locked" or "Too many failed login attempts."

**Resolution Steps:**
1. Wait 15 minutes for the automatic lockout to expire.
2. Use the password reset process to unlock immediately.
3. If you suspect unauthorized access, contact support immediately.
4. Enable two-factor authentication (2FA) after regaining access.

### Issue 3: SSO / Single Sign-On Issues

**Symptoms:** Redirect loops, "SAML configuration error", or failure to authenticate via your company's identity provider.

**Resolution Steps:**
1. Confirm your organization's SSO provider is configured correctly in your admin dashboard.
2. Verify that your user email matches the email in your identity provider.
3. Clear browser cookies and cache, then retry.
4. Contact your IT administrator to verify SAML assertions are correctly configured.
5. Check that the ACS URL and Entity ID in your IdP match those in our platform settings.

### Issue 4: Two-Factor Authentication Problems

**Symptoms:** 2FA code not accepted, or not receiving SMS/authenticator codes.

**Resolution Steps:**
1. Ensure your device clock is synchronized (TOTP codes are time-sensitive).
2. If using an authenticator app, re-sync time settings.
3. If using SMS, verify your phone number in account settings.
4. Use backup codes if available.
5. Contact support to temporarily disable 2FA with identity verification.

### Issue 5: Browser Compatibility

**Symptoms:** Login page fails to load, buttons unresponsive, or infinite loading.

**Resolution Steps:**
1. Use a supported browser: Chrome 90+, Firefox 88+, Edge 90+, Safari 14+.
2. Disable browser extensions, especially ad blockers or VPN extensions.
3. Clear browser cache and cookies.
4. Try an incognito / private browsing window.

## Support Contact

If the above steps do not resolve your issue, contact support at support@example.com or call 1-800-SUPPORT.
