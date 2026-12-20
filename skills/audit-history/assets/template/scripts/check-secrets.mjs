// Gate step 0c (Section 11.3, "No secrets in the repo or logs"): nothing that looks like a secret, a database, a
// build output or a private file is tracked, or about to be (untracked files that .gitignore doesn't exclude).
//
//   node scripts/check-secrets.mjs
//
// It is a safety net, not proof: a clean run doesn't mean the repository holds no secrets. If it flags a real
// secret, remove the file AND rotate the secret (Section 16); deleting it from Git doesn't make it private again.
// A false positive is fixed by tightening the pattern here, never by renaming the value to dodge it.
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, statSync } from "node:fs";

const thisFile = "scripts/check-secrets.mjs";
const maxFileBytes = 15 * 1024 * 1024;

// Files that should never be in the repository, whatever they contain.
const forbiddenFiles = [
  ["environment file", /(^|\/)\.env(?!.*\.example$)(\..*)?$/],
  ["private key or certificate", /\.(pem|key|pfx|p12|p8|jks|keystore)$/i],
  ["database or backup", /\.(mdf|ldf|bak|bacpac|sqlite\d*|db)$/i],
  ["build output or dependencies", /(^|\/)(node_modules|bin|obj|dist|\.next)\//],
  ["cloud credentials file", /(^|\/)(google-services\.json|GoogleService-Info\.plist|client_secret[^/]*\.json)$/],
];

// Text that looks like a real secret.
const secretPatterns = [
  ["private key", /-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----/],
  ["AWS access key", /\bAKIA[0-9A-Z]{16}\b/],
  ["Google API key", /\bAIza[0-9A-Za-z_-]{35}\b/],
  ["GitHub token", /\bgh[opusr]_[0-9A-Za-z]{36,}\b/],
  ["OpenAI or Anthropic key", /\bsk-(proj-|svcacct-|ant-)?[A-Za-z0-9_-]{32,}/],
  ["Stripe live key", /\b[rs]k_live_[0-9A-Za-z]{20,}\b/],
  ["Slack token", /\bxox[abprs]-[0-9A-Za-z-]{10,}/],
  ["JSON web token", /\beyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}/],
  ["service account key", /"private_key"\s*:\s*"-----BEGIN/],
  ["connection string with a password", /;\s*(Password|Pwd)\s*=\s*(?!\s*[;"'<$]|\s*\{\{)[^;"'\s]{6,}/i],
  // TEMPLATE: add the project's production hosts, IP addresses and database names, so a script or test that
  // points at production is caught, e.g. ["production target", /shop\.example\.com|203\.0\.113\.7/],
];

// Values like "change-me" or "<password>" are placeholders, not secrets.
const placeholder = /change|example|placeholder|your|dummy|sample|test|fake|xxx|\*\*\*|</i;

const list = (...args) => execFileSync("git", args, { encoding: "utf8" }).split("\0").filter(Boolean);
const files = [...new Set([...list("ls-files", "-z"), ...list("ls-files", "-z", "--others", "--exclude-standard")])];
const findings = [];

for (const file of files) {
  if (file === thisFile || !existsSync(file)) continue;
  for (const [rule, pattern] of forbiddenFiles) {
    if (pattern.test(file)) findings.push(`${file}: ${rule}`);
  }
  if (statSync(file).size > maxFileBytes) findings.push(`${file}: larger than 15 MB`);

  const bytes = readFileSync(file);
  const isBinary = bytes.subarray(0, 8000).includes(0);
  if (isBinary) continue;
  const lines = bytes.toString("utf8").split(/\r?\n/);
  lines.forEach((line, index) => {
    for (const [rule, pattern] of secretPatterns) {
      const match = line.match(pattern);
      if (match && !placeholder.test(match[0])) findings.push(`${file}:${index + 1}: possible ${rule}`);
    }
  });
}

if (findings.length) {
  console.error(findings.join("\n"));
  console.error(`\n${findings.length} finding(s) in ${files.length} files.`);
  process.exitCode = 1;
} else {
  console.log(`No secrets or stray files in ${files.length} files.`);
}
