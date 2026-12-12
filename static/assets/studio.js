const { createApp, ref, onMounted, onBeforeUnmount } = Vue;

createApp({
  components: { ReelLane, BlockDeck, MeterRail, ContestBoard },
  setup() {
    const token = ref(localStorage.getItem("ribwave.token") || "");
    const user = ref(null);
    const badge = ref("rib01");
    const pin = ref("rib01");
    const err = ref("");
    const busy = ref(false);
    const reels = ref([]);
    const onAir = ref([]);
    const scrap = ref([]);
    const power = ref([]);
    const contest = ref(null);
    const preview = ref(null);
    const selectedId = ref(0);
    const lastGate = ref(null);
    const form = ref({ reel_no: "RW-PATH-12", hex_body: "", note: "", lane: "" });
    let pollTimer = null;
    let refreshing = false;

    function authHeaders() {
      return {
        Authorization: "Bearer " + token.value,
        "Content-Type": "application/json",
      };
    }

    async function readJson(response) {
      const text = await response.text();
      let data = null;
      if (text) {
        try { data = JSON.parse(text); } catch (error) { data = null; }
      }
      if (!response.ok) {
        const detail = data && data.detail;
        const message = typeof detail === "string" ? detail : text || "请求没有完成";
        throw new Error(message);
      }
      return data;
    }

    async function api(path, options) {
      const response = await fetch(path, {
        ...(options || {}),
        headers: { ...authHeaders(), ...((options && options.headers) || {}) },
      });
      return readJson(response);
    }

    async function refresh() {
      if (!token.value || refreshing) return;
      refreshing = true;
      try {
        const [me, reelsData, onAirData, scrapData, powerData, contestData] = await Promise.all([
          api("/api/studio/me"),
          api("/api/studio/reels"),
          api("/api/studio/on-air"),
          api("/api/studio/scrap"),
          api("/api/studio/power"),
          api("/api/studio/contest/board"),
        ]);
        user.value = me;
        reels.value = reelsData;
        onAir.value = onAirData;
        scrap.value = scrapData;
        power.value = powerData;
        contest.value = contestData;
      } finally {
        refreshing = false;
      }
    }

    async function doLogin() {
      err.value = "";
      busy.value = true;
      try {
        const data = await readJson(await fetch("/api/studio/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ badge: badge.value, pin: pin.value }),
        }));
        token.value = data.token;
        localStorage.setItem("ribwave.token", data.token);
        await refresh();
        if (reels.value.length) pick(reels.value[0]);
      } catch (error) {
        err.value = error.message || "登录没有完成";
      } finally {
        busy.value = false;
      }
    }

    function logout() {
      token.value = "";
      user.value = null;
      contest.value = null;
      localStorage.removeItem("ribwave.token");
    }

    async function decodeHex(hexBody) {
      preview.value = await api("/api/studio/decode", {
        method: "POST",
        body: JSON.stringify({ hex_body: hexBody }),
      });
    }

    async function pick(row) {
      selectedId.value = row.id;
      form.value = {
        reel_no: row.reel_no,
        hex_body: row.hex_body,
        note: row.note || "",
        lane: form.value.lane || (row.path_lane || ""),
      };
      try {
        await decodeHex(row.hex_body);
      } catch (error) {
        err.value = error.message || "解码没有完成";
      }
    }

    async function decode() {
      err.value = "";
      busy.value = true;
      try {
        await decodeHex(form.value.hex_body);
      } catch (error) {
        err.value = error.message || "解码没有完成";
      } finally {
        busy.value = false;
      }
    }

    async function push() {
      err.value = "";
      busy.value = true;
      try {
        const result = await api("/api/studio/push", {
          method: "POST",
          body: JSON.stringify({
            reel_no: form.value.reel_no,
            hex_body: form.value.hex_body,
            note: form.value.note,
            lane: form.value.lane || "",
          }),
        });
        preview.value = result.preview;
        await refresh();
        const found = reels.value.find((row) => row.reel_no === form.value.reel_no);
        if (found) selectedId.value = found.id;
        if (result.contest && result.contest.stage === "awaiting") {
          err.value = "";
        }
      } catch (error) {
        err.value = error.message || "推进没有完成";
      } finally {
        busy.value = false;
      }
    }

    async function loadSample() {
      err.value = "";
      try {
        const band = (form.value.reel_no || "").trim() || "RW-PATH-12";
        const data = await api("/api/studio/contest/sample?band_no=" + encodeURIComponent(band));
        const lane = form.value.lane || "FIBER_MAIN";
        const frame = data.frames[lane] || data.frames.FIBER_MAIN;
        form.value.reel_no = data.band_no;
        form.value.hex_body = frame.hex_body;
        form.value.note = frame.note || "";
        await decodeHex(frame.hex_body);
      } catch (error) {
        err.value = error.message || "样帧载入没有完成";
      }
    }

    async function replayCollision() {
      err.value = "";
      busy.value = true;
      try {
        const result = await api("/api/studio/contest/replay", {
          method: "POST",
          body: JSON.stringify({ band_no: "RW-PATH-12" }),
        });
        lastGate.value = result.gate_ms;
        form.value.reel_no = "RW-PATH-12";
        await refresh();
        const newest = reels.value.find((row) => row.band_no === "RW-PATH-12");
        if (newest) selectedId.value = newest.id;
      } catch (error) {
        err.value = error.message || "双路对撞复现没有完成";
      } finally {
        busy.value = false;
      }
    }

    async function decideCase(payload) {
      const caseId = payload && payload.id;
      const lane = payload && payload.lane;
      err.value = "";
      busy.value = true;
      try {
        await api(`/api/studio/contest/${caseId}/decide`, {
          method: "POST",
          body: JSON.stringify({ winner_lane: lane }),
        });
        await refresh();
      } catch (error) {
        err.value = error.message || "裁决没有完成";
      } finally {
        busy.value = false;
      }
    }

    async function refreshContest() {
      err.value = "";
      try {
        contest.value = await api("/api/studio/contest/board");
      } catch (error) {
        err.value = error.message || "裁决面刷新没有完成";
      }
    }

    onMounted(async () => {
      if (token.value) {
        try {
          await refresh();
          if (reels.value.length) await pick(reels.value[0]);
        } catch (error) {
          logout();
        }
      }
      pollTimer = setInterval(() => {
        if (token.value && user.value) {
          refresh().catch(() => {});
        }
      }, 5000);
    });

    onBeforeUnmount(() => {
      if (pollTimer) clearInterval(pollTimer);
    });

    return {
      token, user, badge, pin, err, busy, reels, onAir, scrap, power, contest,
      preview, selectedId, form, lastGate,
      doLogin, logout, pick, decode, push, loadSample,
      replayCollision, decideCase, refreshContest,
    };
  },
  template: `
    <div v-if="!user" class="gate">
      <form class="gate-card" @submit.prevent="doLogin">
        <p class="eyebrow">RIBWAVE · ribwave-12</p>
        <h1>江岸发射台</h1>
        <p class="lede">单屏机房：左带轴时间线 · 中组块作曲 · 右功率/播出册/废组 · 下主备裁决面。</p>
        <div class="rule-lock">
          <strong>主备发射通路冲突规则（已选定，不再更改）</strong>
          <p>乙路径：RW-PATH-12 光缆主路与微波备路同带号帧并发对撞时，两路先双双暂挂废组匣冲突草稿、正式播出册零增；值机员登录后在裁决面拍板唯一胜出信道，一次性转正唯一在播条目，落选流永久封存废组区。甲路径先到先占口径本台不启用。</p>
        </div>
        <label>工号</label>
        <input v-model="badge" autocomplete="username" />
        <label>口令</label>
        <input v-model="pin" type="password" autocomplete="current-password" />
        <p class="err">{{ err }}</p>
        <button class="primary" type="submit" :disabled="busy">进入机房</button>
        <p class="gate-hint">工号 rib01 / 口令 rib01（主值）；另有 rib02 备值、rib03 夜班</p>
      </form>
    </div>
    <div v-else class="desk desk-console">
      <header class="topbar">
        <div class="brand">
          <strong>江岸发射台 · 播控机房</strong>
          <span>{{ user.desk }} · {{ user.display_name }} · 主备通路冲突 ribwave-12</span>
        </div>
        <div class="row topbar-right">
          <span class="rule-chip" title="本台选定乙路径，不混用甲路径">规则乙 · 双挂废组匣 · 人工裁决</span>
          <span class="err">{{ err }}</span>
          <span class="who">登录条：{{ user.badge }}</span>
          <button class="ghost" type="button" @click="logout">交班退出</button>
        </div>
      </header>
      <main class="stage tri stage-fixed">
        <reel-lane :reels="reels" :selected-id="selectedId" @pick="pick"></reel-lane>
        <block-deck
          heading="组块作曲台"
          :form="form"
          :preview="preview"
          :busy="busy"
          :show-blocks="true"
          @decode="decode"
          @push="push"
          @sample="loadSample"
        ></block-deck>
        <meter-rail :power="power" :on-air="onAir" :scrap="scrap" :lamps="contest ? contest.lamps : []"></meter-rail>
      </main>
      <contest-board
        :board="contest"
        :busy="busy"
        :last-gate="lastGate"
        @decide="decideCase"
        @replay="replayCollision"
        @refresh="refreshContest"
      ></contest-board>
    </div>
  `,
}).mount("#app");
