import "server-only";

/**
 * Sends sign-in emails. No email provider is connected yet:
 *   - development: the link is printed to the server log
 *   - production: throws until a provider is configured (MAIL_PROVIDER), so nobody waits for an email that never comes
 * To connect one (e.g. Postmark, Amazon SES, Resend, or SMTP), implement it here; nothing else needs to change.
 */
export class MailNotConfigured extends Error {}

export async function sendSignInEmail(to: string, link: string) {
  if (process.env.NODE_ENV !== "production") {
    console.info(`\n[mail] Sign-in link for ${to}:\n${link}\n`);
    return;
  }
  throw new MailNotConfigured("Email sending is not configured yet");
}
