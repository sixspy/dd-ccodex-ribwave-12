window.ReelLane = {
  props: {
    reels: { type: Array, default: () => [] },
    selectedId: { type: Number, default: 0 },
  },
  emits: ["pick"],
  computed: {
    bands() {
      const seen = new Set();
      const out = [];
      for (const row of this.reels) {
        const band = row.band_no || (row.path_lane ? row.reel_no : "");
        if (band && !seen.has(band)) {
          seen.add(band);
          out.push(band);
        }
      }
      return out.slice(0, 6);
    },
  },
  methods: {
    label(verdict) {
      if (verdict === "aired") return "在播";
      if (verdict === "scrapped") return "废组";
      if (verdict === "contest_hold") return "待裁";
      if (verdict === "sealed") return "封存";
      return "未定";
    },
    laneText(lane) {
      if (lane === "FIBER_MAIN") return "光缆主路";
      if (lane === "MICRO_BACKUP") return "微波备路";
      return "";
    },
    clock(text) {
      if (!text) return "";
      return String(text).replace("T", " ").replace("+00:00", "").slice(0, 19);
    },
  },
  template: `
    <aside class="lane">
      <header class="lane-head">
        <p class="eyebrow">带轴 · 时间线</p>
        <h2>带轴时间线</h2>
        <div class="axis-legend">
          <span v-for="band in bands" :key="band" class="band-axis-chip">{{ band }}</span>
          <span class="legend-item"><i class="dot fiber"></i>光缆主路</span>
          <span class="legend-item"><i class="dot micro"></i>微波备路</span>
        </div>
      </header>
      <div class="lane-scroll">
        <button
          v-for="row in reels"
          :key="row.id"
          class="reel-card"
          :class="{ on: row.id === selectedId, bad: row.verdict !== 'aired', good: row.verdict === 'aired', hold: row.verdict === 'contest_hold', sealed: row.verdict === 'sealed' }"
          @click="$emit('pick', row)"
        >
          <span class="tick">{{ clock(row.received_at) }}</span>
          <strong>{{ row.reel_no }}</strong>
          <span class="chip-row">
            <em class="chip" :class="row.verdict === 'aired' ? 'good' : (row.verdict === 'contest_hold' ? 'hold' : (row.verdict === 'sealed' ? 'sealed' : 'bad'))">{{ label(row.verdict) }}</em>
            <em v-if="row.path_lane" class="chip lane-chip" :class="row.path_lane === 'FIBER_MAIN' ? 'fiber' : 'micro'">{{ laneText(row.path_lane) }}</em>
          </span>
          <span class="meta">{{ row.pi_hex || '----' }} · {{ row.group_label || '未解' }} · {{ row.badge }}</span>
          <span class="ps">{{ row.ps_text || row.note || '没有备注' }}</span>
        </button>
        <p v-if="!reels.length" class="empty">这班还没有带轴</p>
      </div>
    </aside>
  `,
};
