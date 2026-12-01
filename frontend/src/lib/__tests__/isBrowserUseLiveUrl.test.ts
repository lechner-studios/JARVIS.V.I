import { describe, expect, it } from "vitest";

import { isBrowserUseLiveUrl } from "../useResearchStream";

describe("isBrowserUseLiveUrl", () => {
  it("accepts the Browser Use live-view host over https", () => {
    expect(isBrowserUseLiveUrl("https://live.browser-use.com/?wss=abc")).toBe(true);
  });

  it("rejects URLs that only contain the host as a substring", () => {
    expect(isBrowserUseLiveUrl("https://example.com/?next=live.browser-use.com")).toBe(false);
    expect(isBrowserUseLiveUrl("https://live.browser-use.com.example.com/")).toBe(false);
    expect(isBrowserUseLiveUrl("https://example.com/live.browser-use.com")).toBe(false);
  });

  it("rejects other schemes and unparseable input", () => {
    expect(isBrowserUseLiveUrl("http://live.browser-use.com/")).toBe(false);
    expect(isBrowserUseLiveUrl("javascript:alert(1)//live.browser-use.com")).toBe(false);
    expect(isBrowserUseLiveUrl("live.browser-use.com")).toBe(false);
  });
});
