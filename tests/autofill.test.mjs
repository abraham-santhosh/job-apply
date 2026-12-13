import assert from "node:assert/strict";
import { test } from "node:test";
import { fillContact } from "../scripts/autofill.mjs";

const url = "https://careers.example.org/apply/42";

test("fills only a uniquely identified visible and enabled field", async () => {
  const values = [];
  const page = {
    url: () => url,
    getByLabel: pattern => ({
      count: async () => pattern.test("Email address") ? 1 : 2,
      isVisible: async () => true,
      isEnabled: async () => true,
      fill: async value => values.push(value),
    }),
  };
  assert.deepEqual(await fillContact(page, url, {
    email: "asha@example.org", phone: "555", password: "ignored",
  }), { filled: ["email"], manual: ["phone"] });
  assert.deepEqual(values, ["asha@example.org"]);
});

test("rejects any unexpected destination before resolving a field", async () => {
  await assert.rejects(fillContact({url: () => "https://other.example.org/apply/42"},
                                  url, {email: "asha@example.org"}));
});
