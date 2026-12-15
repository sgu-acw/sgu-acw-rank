/**
 * 语言服务诊断的版本闸门。
 *
 * pyright / clangd 每次分析完就会推一条 publishDiagnostics。用户连续输入时，
 * 中间状态的分析结果会晚到；如果不看版本就把它按当前文本的位置画出来，
 * 会出现「明明写对了却报 r is not defined」这种错位红波浪线（诊断消息来自
 * 上一次代码，坐标却被套在新代码上）。
 *
 * 这里按文档版本号收口：
 * - 收到旧版本（小于当前已发送版本）的诊断直接丢掉；
 * - 等待者只认自己那次 didChange 对应（或更新）的结果；
 * - 等不到就超时返回空列表，绝不回退到旧诊断。
 *
 * 某些服务器（clangd）不回报版本号：publish(version=null) 当作当前版本处理。
 */
export class DiagnosticGate<T> {
  private version = 0
  private diagnostics: T[] = []
  private diagnosticsVersion: number | null = null
  private waiters: Array<() => void> = []

  /** 分配下一份文档版本号（didOpen / didChange 都用它）。 */
  nextVersion(): number {
    this.version += 1
    return this.version
  }

  /** 收到 publishDiagnostics。 */
  publish(version: number | null, diagnostics: T[]): void {
    if (version !== null && version < this.version) return
    this.diagnostics = diagnostics
    this.diagnosticsVersion = version
    for (const wake of [...this.waiters]) wake()
  }

  /** 等这份版本（或更新版本）的诊断；超时返回空列表而不是旧诊断。 */
  waitFor(version: number, timeoutMs: number): Promise<T[]> {
    // 需要的版本已经算完（pin 在缓存里）直接返回，不必再等下一轮推送。
    if (this.diagnosticsVersion !== null && this.diagnosticsVersion >= version) {
      return Promise.resolve(this.diagnostics)
    }
    return new Promise(resolve => {
      const finish = (value: T[]) => {
        clearTimeout(timer)
        const index = this.waiters.indexOf(wake)
        if (index >= 0) this.waiters.splice(index, 1)
        resolve(value)
      }
      const wake = () => {
        if (this.diagnosticsVersion !== null && this.diagnosticsVersion < version) return
        finish(this.diagnostics)
      }
      const timer = setTimeout(() => finish([]), timeoutMs)
      this.waiters.push(wake)
    })
  }
}
