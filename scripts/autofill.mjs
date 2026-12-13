/**
 * Fill uniquely labelled contact fields on a verified application page.
 * The caller supplies its authenticated Playwright-compatible page.
 */
export async function fillContact(page, approvedUrl, contact) {
  const current = new URL(await page.url());
  const approved = new URL(approvedUrl);
  if (approved.protocol !== "https:" || approved.username || approved.password
      || current.href !== approved.href) {
    throw new Error("The open page must match the verified HTTPS application URL.");
  }
  const fields = [
    ["firstName", /^(first|given) name$/i],
    ["lastName", /^(last|family) name$|^surname$/i],
    ["name", /^full name$/i],
    ["email", /^email( address)?$/i],
    ["phone", /^(mobile( phone)?|phone)( number)?$/i],
  ];
  const filled = [];
  const manual = [];
  for (const [key, label] of fields) {
    if (typeof contact[key] !== "string" || !contact[key].trim()) continue;
    const field = page.getByLabel(label);
    if (await page.url() !== approved.href) throw new Error("Application page changed.");
    if (await field.count() === 1 && await field.isVisible() && await field.isEnabled()) {
      try {
        await field.fill(contact[key], { timeout: 2500 });
        filled.push(key);
      } catch {
        manual.push(key);
      }
    } else {
      manual.push(key);
    }
  }
  return { filled, manual };
}
