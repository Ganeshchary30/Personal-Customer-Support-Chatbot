# User Management Guide

## Overview

This guide covers managing users, roles, permissions, and teams within your organization's account.

## User Roles

### Owner
- Full administrative access.
- Manage billing, delete account.
- Cannot be removed by other admins.
- Only one owner per organization.

### Administrator
- Add/remove users and manage roles.
- Access all features and settings.
- Cannot manage billing or delete the organization.

### Manager
- View and edit team members' content.
- Access reporting dashboards.
- Cannot manage billing or user roles.

### Member (Standard)
- Default role for new users.
- Access to assigned projects and features.
- Cannot manage users or billing.

### Viewer (Read-Only)
- Read-only access to assigned content.
- Cannot create, edit, or delete resources.
- Useful for external stakeholders or auditors.

## Inviting Users

1. Navigate to **Settings → Users → Invite User**.
2. Enter the user's email address.
3. Select their role from the dropdown.
4. (Optional) Assign them to specific teams.
5. Click **Send Invitation**.

**Invitation Expiry:** Invitations expire after 7 days. Re-send from the pending invitations list.

**Bulk Invite:** Upload a CSV file with columns: `email`, `role`, `team` for bulk onboarding.

## Removing Users

1. Go to **Settings → Users**.
2. Find the user and click **...** → **Remove User**.
3. Confirm the removal.

**Note:** Removing a user does not delete their content. You can reassign ownership of their content during or after removal.

## Managing Teams

Teams group users for easier permission management and project assignment.

### Creating a Team:
1. Go to **Settings → Teams → New Team**.
2. Name the team and add a description.
3. Add members by searching email or name.
4. Assign team-level permissions to projects.

### Team Permissions:
- Teams can be granted access to specific projects/workspaces.
- Individual user permissions override team permissions when more restrictive.

## Single Sign-On (SSO) User Provisioning

With SSO enabled (Professional/Enterprise plans):
- **Just-in-Time (JIT) Provisioning:** New users who authenticate via SSO are automatically created.
- **SCIM Provisioning:** Sync users and groups automatically from your identity provider (Okta, Azure AD, etc.).
- Deprovisioning: Removing a user from your IdP automatically disables them on our platform.

## Password Policy

- Minimum 8 characters.
- Must include uppercase, lowercase, number, and special character.
- Cannot reuse the last 5 passwords.
- Enterprise: Configurable password policy via admin dashboard.

## Audit Logs

All user management actions are logged in **Settings → Audit Logs**:
- User invited, removed, role changed.
- Login events (success and failure).
- Permission changes.
- Data export events.

Audit logs retained for 12 months (Enterprise: 24 months).
