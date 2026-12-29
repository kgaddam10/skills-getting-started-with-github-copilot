const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

class Element {
  constructor(tagName) {
    this.tagName = tagName;
    this.children = [];
    this.attributes = {};
    this.handlers = {};
    this.value = "";
    this.textContent = "";
    this.className = "";
    this.classList = { add() {}, remove() {} };
  }

  appendChild(child) {
    this.children.push(child);
  }

  setAttribute(name, value) {
    this.attributes[name] = value;
  }

  addEventListener(event, handler) {
    this.handlers[event] = handler;
  }

  set innerHTML(value) {
    this.html = value;
    this.children = [];
    if (this.tagName === "select") this.value = "";
  }
}

async function setup(deleteResponse, signupResponse) {
  const elements = {
    "activities-list": new Element("div"),
    activity: new Element("select"),
    email: new Element("input"),
    "signup-form": new Element("form"),
    message: new Element("div"),
  };
  elements["signup-form"].reset = () => {
    elements.email.value = "";
    elements.activity.value = "";
  };
  let ready;
  const document = {
    getElementById: (id) => elements[id],
    createElement: (tag) => new Element(tag),
    addEventListener: (event, handler) => { if (event === "DOMContentLoaded") ready = handler; },
  };
  const calls = [];
  let participants = ["a+test@example.com", "b@example.com"];
  const fetch = async (url, options) => {
    calls.push({ url, options });
    if (options?.method === "DELETE") {
      if (deleteResponse.ok) participants = ["b@example.com"];
      return deleteResponse;
    }
    if (options?.method === "POST") {
      if (signupResponse.ok) participants = [...participants, "new@example.com"];
      return signupResponse;
    }
    return {
      json: async () => ({
        "Chess Club": { description: "Chess", schedule: "Friday", max_participants: 4, participants },
      }),
    };
  };
  const source = fs.readFileSync(path.join(__dirname, "../src/static/app.js"), "utf8");
  vm.runInNewContext(source, { document, fetch, console: { error() {} }, setTimeout() {} });
  ready();
  await new Promise(setImmediate);
  return { elements, calls };
}

function participantSection(elements) {
  return elements["activities-list"].children[0].children.find(
    (child) => child.className === "activity-participants"
  );
}

test("delete button unregisters participant and refreshes the card", async () => {
  const { elements, calls } = await setup({ ok: true });
  elements.activity.value = "Chess Club";
  const section = participantSection(elements);
  const button = section.children[1].children[0].children[1];
  assert.equal(button.attributes["aria-label"], "Unregister a+test@example.com from Chess Club");
  await button.handlers.click();
  assert.equal(calls[1].url, "/activities/Chess%20Club/signup?email=a%2Btest%40example.com");
  assert.equal(calls[1].options.method, "DELETE");
  const updated = participantSection(elements);
  assert.equal(updated.children[0].textContent, "Participants (1)");
  assert.equal(updated.children[1].children[0].children[0].textContent, "b@example.com");
  assert.equal(elements.activity.value, "Chess Club");
});

test("delete failure is shown and leaves participant in place", async () => {
  const { elements } = await setup({
    ok: false,
    json: async () => ({ detail: "Student not found" }),
  });
  const section = participantSection(elements);
  const button = section.children[1].children[0].children[1];
  await button.handlers.click();
  assert.equal(section.children[2].textContent, "Student not found");
  assert.equal(section.children[1].children.length, 2);
  assert.equal(button.disabled, false);
});

test("successful signup refreshes participant list and availability without reloading", async () => {
  const { elements, calls } = await setup(null, {
    ok: true,
    json: async () => ({ message: "Signed up" }),
  });
  elements.email.value = "new@example.com";
  elements.activity.value = "Chess Club";
  let prevented = false;
  await elements["signup-form"].handlers.submit({ preventDefault() { prevented = true; } });

  assert.equal(prevented, true);
  assert.equal(calls[1].options.method, "POST");
  assert.equal(calls[2].url, "/activities");
  const card = elements["activities-list"].children[0];
  const section = participantSection(elements);
  assert.match(card.html, /1 spots left/);
  assert.equal(section.children[0].textContent, "Participants (3)");
  assert.equal(section.children[1].children[2].children[0].textContent, "new@example.com");
  assert.equal(elements.message.textContent, "Signed up");
});

test("failed signup displays the error without changing the card", async () => {
  const { elements, calls } = await setup(null, {
    ok: false,
    json: async () => ({ detail: "Student already signed up" }),
  });
  elements.email.value = "a+test@example.com";
  elements.activity.value = "Chess Club";
  await elements["signup-form"].handlers.submit({ preventDefault() {} });

  assert.equal(calls.length, 2);
  assert.equal(participantSection(elements).children[0].textContent, "Participants (2)");
  assert.equal(elements.message.textContent, "Student already signed up");
  assert.equal(elements.message.className, "error");
});
