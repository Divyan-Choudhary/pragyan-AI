export class WaveVisualizer {
  constructor() {
    this.element = document.createElement('canvas');
    this.element.className = 'wave-visualizer';
    this.ctx = this.element.getContext('2d');
    
    // Internal state
    this.analyser = null;
    this.dataArray = null;
    this.animationId = null;
    this.isActive = false;

    // Resize handling
    window.addEventListener('resize', () => this.resize());
    // Initial size
    requestAnimationFrame(() => this.resize());
  }

  resize() {
    const parent = this.element.parentElement;
    if (parent) {
      this.element.width = parent.clientWidth;
      this.element.height = parent.clientHeight || 100; // Default height if parent has 0
    }
  }

  /**
   * Bind to an active Web Audio API stream
   */
  start(stream) {
    if (this.isActive) return;
    this.isActive = true;

    try {
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      this.analyser = audioCtx.createAnalyser();
      this.analyser.fftSize = 2048;
      
      const source = audioCtx.createMediaStreamSource(stream);
      source.connect(this.analyser);
      
      const bufferLength = this.analyser.frequencyBinCount;
      this.dataArray = new Uint8Array(bufferLength);
      
      this.draw();
    } catch (err) {
      console.warn("WaveVisualizer Web Audio API failed:", err);
      // Fallback: draw idle wave if audio API is blocked
      this.drawIdle();
    }
  }

  stop() {
    this.isActive = false;
    if (this.animationId) cancelAnimationFrame(this.animationId);
    this.ctx.clearRect(0, 0, this.element.width, this.element.height);
    // Draw flat line or idle wave
    this.drawIdle();
  }

  draw() {
    if (!this.isActive) return;

    this.animationId = requestAnimationFrame(() => this.draw());

    this.analyser.getByteTimeDomainData(this.dataArray);

    this.ctx.fillStyle = '#0A0A0A'; // Deep dark mode background
    this.ctx.fillRect(0, 0, this.element.width, this.element.height);

    this.ctx.lineWidth = 2;
    this.ctx.strokeStyle = '#FFFFFF'; // High contrast wave
    this.ctx.beginPath();

    const sliceWidth = this.element.width * 1.0 / this.dataArray.length;
    let x = 0;

    for (let i = 0; i < this.dataArray.length; i++) {
      const v = this.dataArray[i] / 128.0;
      const y = v * (this.element.height / 2);

      if (i === 0) {
        this.ctx.moveTo(x, y);
      } else {
        this.ctx.lineTo(x, y);
      }

      x += sliceWidth;
    }

    this.ctx.lineTo(this.element.width, this.element.height / 2);
    this.ctx.stroke();
  }

  drawIdle() {
    this.ctx.fillStyle = '#0A0A0A';
    this.ctx.fillRect(0, 0, this.element.width, this.element.height);
    
    this.ctx.lineWidth = 1;
    this.ctx.strokeStyle = 'rgba(255, 255, 255, 0.2)';
    this.ctx.beginPath();
    this.ctx.moveTo(0, this.element.height / 2);
    this.ctx.lineTo(this.element.width, this.element.height / 2);
    this.ctx.stroke();
  }
}
