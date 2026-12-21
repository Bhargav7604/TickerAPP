// C2 plans, C8 my data: calls for the account pages. Downloads go through fetch with the sign-in header.
export function makeAccountApi(request, baseUrl = "") {
  async function call(route, method = "GET", body = null, signal) {
    const result = await request(route, method, body, false, false, true, signal);
    if (result?.type !== "success") throw new Error(result?.message || "Something went wrong. Try again.");
    return result;
  }
  async function download(route, filename) {
    const response = await fetch(`${baseUrl}/api/${route}`, { headers: { Authorization: `jwt-token ${localStorage.getItem("jwt-token")}` } });
    if (!response.ok) throw new Error("The download did not work. Try again.");
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return {
    plans: signal => call("plans/", "GET", null, signal),
    subscribe: planId => call("plans/subscribe/", "POST", { planId }),
    coupon: code => call("plans/coupon/", "POST", { code }),
    communityJoined: () => call("plans/community/", "POST", {}),
    cancel: () => call("plans/cancel/", "POST", {}),
    invoice: number => download(`plans/invoices/${encodeURIComponent(number)}/`, `${number}.html`),
    exportData: () => download("me/export/", "samatryx-terminal-my-data.json"),
    deleteAccount: password => call("me/delete/", "POST", { password }),
  };
}
