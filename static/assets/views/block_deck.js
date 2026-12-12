window.BlockDeck = {
  props: {
    form: { type: Object, required: true },
    preview: { type: Object, default: null },
    busy: { type: Boolean, default: false },
    heading: { type: String, default: "分组预览" },
    showPush: { type: Boolean, default: true },
    showDecode: { type: Boolean, default: true },
    showBlocks: { type: Boolean, default: true },
    showSample: { type: Boolean, default: true },
  },
  emits: ["decode", "push", "sample"],
  computed: {
    blocks() {
      return (this.preview && this.preview.blocks) || [];
    },
    afText() {
      const rows = (this.preview && this.preview.af) || [];
      if (!rows.length) return "这组没有交替频率";
      return rows.map((item) => item.label).join("  ");
    },
  },
  methods: {
    bitHint(block) {
      if (!block || block.ok) return "校验对齐";
      if (block.clash) return "偏移落到另一组型";
      if (block.error_bit === null || block.error_bit === undefined) return "校验对不上";
      return "高位起第 " + (block.error_bit + 1) + " 位";
    },
  },
  template: `
    <section class="deck">
      <header class="deck-head">
        <p class="eyebrow">RDS 组块作曲</p>
        <h2>{{ heading }}</h2>
      </header>
      <div class="composer">
        <label>带号（播控带号 / 争用键）</label>
        <input v-model="form.reel_no" maxlength="40" placeholder="例如 RW-PATH-12" />
        <label>来路通路（ribwave-12 主备争用）</label>
        <select v-model="form.lane">
          <option value="">常规推进 · 不区分通路</option>
          <option value="FIBER_MAIN">光缆主路</option>
          <option value="MICRO_BACKUP">微波备路</option>
        </select>
        <p class="lane-hint" v-if="form.lane">
          已选{{ form.lane === 'FIBER_MAIN' ? '光缆主路' : '微波备路' }}：
          送入后按乙路径会合——同带号双路到齐即双双暂挂废组匣，裁决前不进正式播出册。
        </p>
        <label>分组十六进制</label>
        <textarea v-model="form.hex_body" spellcheck="false" placeholder="四块信息字，或带校验字的 28 位"></textarea>
        <label>备注</label>
        <input v-model="form.note" maxlength="200" />
        <div class="row composer-actions">
          <button v-if="showSample" class="ghost" type="button" :disabled="busy" @click="$emit('sample')">载入 RW-PATH-12 样帧</button>
          <button v-if="showDecode" class="ghost" type="button" :disabled="busy" @click="$emit('decode')">先预览</button>
          <button v-if="showPush" class="primary" type="button" :disabled="busy" @click="$emit('push')">送入播出</button>
        </div>
      </div>
      <div class="summary" v-if="preview">
        <div>
          <b>{{ preview.group_code || '未解出' }}</b>
          <span v-if="preview.pi_hex"> · {{ preview.pi_hex }} {{ preview.call_name }}</span>
          <span v-if="preview.pty_name"> · {{ preview.pty_name }}</span>
        </div>
        <div class="sub">
          {{ preview.crc_label || '还没有校验' }}
          <span v-if="preview.ps_pair"> · 节目名段 {{ preview.ps_pair }}</span>
          <span v-if="preview.clock && preview.clock.iso"> · {{ preview.clock.iso }}</span>
          <span v-if="preview.radiotext && preview.radiotext.text"> · 文本 {{ preview.radiotext.text }}</span>
        </div>
        <div class="sub">{{ afText }}</div>
        <ul class="reasons" v-if="preview.reasons && preview.reasons.length">
          <li v-for="(reason, index) in preview.reasons" :key="index">{{ reason.text }}</li>
        </ul>
      </div>
      <div class="blocks" v-if="showBlocks">
        <article v-for="block in blocks" :key="block.name" class="block" :class="block.ok ? 'ok' : 'bad'">
          <div class="name">块 {{ block.name }}</div>
          <div class="hex">{{ block.info_hex }}</div>
          <div class="tiny">校验 {{ block.check_hex }}</div>
          <div class="tiny">综合征 {{ block.syndrome_hex }} / 预期 {{ block.expected_hex }}</div>
          <div class="tiny">{{ bitHint(block) }}</div>
        </article>
      </div>
    </section>
  `,
};
