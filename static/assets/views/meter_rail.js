window.MeterRail = {
  props: {
    power: { type: Array, default: () => [] },
    onAir: { type: Array, default: () => [] },
    scrap: { type: Array, default: () => [] },
    lamps: { type: Array, default: () => [] },
  },
  computed: {
    aired() {
      const seen = new Set();
      const rows = [];
      for (const slot of this.onAir) {
        const key = (slot.pi_hex || "") + ":" + slot.id;
        if (seen.has(key)) continue;
        seen.add(key);
        rows.push(slot);
      }
      return rows.slice(0, 40);
    },
    lampGroups() {
      const groups = [];
      for (const lamp of this.lamps) {
        let group = groups.find((item) => item.band_no === lamp.band_no);
        if (!group) {
          group = { band_no: lamp.band_no, items: [] };
          groups.push(group);
        }
        group.items.push(lamp);
      }
      return groups;
    },
  },
  methods: {
    width(needle) {
      const ratio = Number(needle.ratio) || 0;
      return Math.max(4, Math.min(100, Math.round(ratio * 100))) + "%";
    },
    music(slot) {
      if (slot.music === 1) return "音乐";
      if (slot.music === 0) return "语音";
      return "";
    },
    laneLabel(code) {
      if (code === "FIBER_MAIN") return "光缆主路";
      if (code === "MICRO_BACKUP") return "微波备路";
      return "";
    },
    dispositionText(disposition) {
      if (disposition === "HOLD_DRAFT") return "冲突草稿";
      if (disposition === "PROMOTED") return "已转正";
      if (disposition === "SEALED_LOST") return "永久封存";
      return "";
    },
  },
  template: `
    <aside class="rail stack-rail">
      <section class="rail-block lamp-block">
        <header class="rail-head">
          <p class="eyebrow">右轨 · 功率指示栏</p>
          <h2>主备通路独享灯</h2>
        </header>
        <div class="rail-scroll lamp-scroll">
          <div v-for="group in lampGroups" :key="group.band_no" class="lamp-group">
            <p class="lamp-band">带号 {{ group.band_no }}</p>
            <article v-for="lamp in group.items" :key="lamp.lane" class="lamp" :class="lamp.state.toLowerCase()">
              <span class="bulb"></span>
              <div class="lamp-text">
                <strong>{{ lamp.lane_label }}</strong>
                <span class="sub">{{ lamp.state_text }}<template v-if="lamp.decided_by"> · {{ lamp.decided_by }}</template></span>
              </div>
              <em class="lamp-state" :class="lamp.state.toLowerCase()">{{ lamp.state === 'EXCLUSIVE' ? '独享' : (lamp.state === 'HOLD' ? '暂挂' : (lamp.state === 'SEALED' ? '封存' : '待命')) }}</em>
            </article>
          </div>
          <p v-if="!lampGroups.length" class="empty">通路灯待裁决面案件派生</p>
        </div>
      </section>
      <section class="rail-block">
        <header class="rail-head"><p class="eyebrow">发射台址针位</p><h2>发射功率针</h2></header>
        <div class="rail-scroll">
          <article v-for="needle in power" :key="needle.site_code" class="needle" :class="{ hot: needle.over }">
            <header>
              <strong>{{ needle.site_name }}</strong>
              <span>{{ needle.alarm }}</span>
            </header>
            <div class="sub">{{ needle.needle_w }} / {{ needle.licensed_w }} 瓦 · 驻波 {{ needle.vswr }}</div>
            <div class="well"><span :style="{ width: width(needle) }"></span></div>
          </article>
          <p v-if="!power.length" class="empty">功率板还没有针位</p>
        </div>
      </section>
      <section class="rail-block">
        <header class="rail-head"><h2>正式播出册</h2></header>
        <div class="rail-scroll book-grid">
          <article v-for="slot in aired" :key="slot.id" class="slot-card" :class="{ 'band-slot': !!slot.band_no, superseded: slot.state === 'superseded' }">
            <strong>{{ slot.call_name || slot.pi_hex }} · {{ slot.group_code }}</strong>
            <span class="lane-tag" v-if="slot.band_no">{{ slot.band_no }} · {{ laneLabel(slot.path_lane) || slot.encoder_lane }}<i v-if="slot.state === 'superseded'">（已让位）</i></span>
            <span class="sub">{{ slot.encoder_lane }} · {{ slot.pty_name }} {{ music(slot) }}</span>
            <span class="ps" v-if="slot.ps_assembled">节目名 {{ slot.ps_assembled }}</span>
            <span class="ps" v-else-if="slot.segment_text">{{ slot.segment_text }}</span>
            <div class="freq" v-if="slot.af_plan && slot.af_plan.length">
              <i v-for="mhz in slot.af_plan" :key="mhz">{{ Number(mhz).toFixed(1) }}</i>
            </div>
          </article>
          <p v-if="!aired.length" class="empty">正式播出册还是空的</p>
        </div>
      </section>
      <section class="rail-block">
        <header class="rail-head"><h2>废组匣</h2></header>
        <div class="rail-scroll">
          <article v-for="ticket in scrap" :key="ticket.id" class="scrap-card" :class="(ticket.disposition || 'normal').toLowerCase()">
            <header class="scrap-head">
              <strong>{{ ticket.reel_no || ('带轴 ' + ticket.reel_id) }}</strong>
              <em v-if="ticket.disposition" class="disp-chip" :class="ticket.disposition.toLowerCase()">{{ dispositionText(ticket.disposition) }}</em>
            </header>
            <span class="lane-tag" v-if="ticket.band_no">{{ ticket.band_no }} · {{ laneLabel(ticket.path_lane) }}</span>
            <span class="ps">{{ ticket.reason_text }}</span>
          </article>
          <p v-if="!scrap.length" class="empty">废组匣是空的</p>
        </div>
      </section>
    </aside>
  `,
};
