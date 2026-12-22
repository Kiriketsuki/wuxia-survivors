import { Worker } from 'node:worker_threads';
import type { MoveId } from '../../src/data/movements.ts';
import type { BotResult, BotRun } from './bot.ts';
import type { CampaignOptions, CampaignResult } from './campaign.ts';
import type { Damage } from './dps.ts';
import type { Done, Job } from './worker.ts';

/** The PC has 16 logical cores. Other people use it at the same time, so 10 is the limit. */
const THREADS = 10;

/** Hands jobs to threads one by one, so a slow job never holds a queue. */
export class Pool {
  private readonly threads: Worker[] = [];

  constructor(n = THREADS) {
    for (let i = 0; i < Math.min(n, THREADS); i++) this.threads.push(new Worker(new URL('./worker.ts', import.meta.url)));
  }

  run(jobs: readonly Job[]): Promise<Done[]> {
    const out: Done[] = new Array(jobs.length);
    let next = 0, left = jobs.length;
    if (!left) return Promise.resolve(out);
    return new Promise((resolve, reject) => {
      const feed = (t: Worker): void => {
        if (next < jobs.length) {
          t.postMessage({ i: next, job: jobs[next] });
          next++;
        }
      };
      for (const t of this.threads) {
        t.removeAllListeners('message');
        t.removeAllListeners('error');
        t.on('error', reject);
        t.on('message', (m: { i: number; done: Done }) => {
          out[m.i] = m.done;
          if (--left === 0) resolve(out);
          else feed(t);
        });
        feed(t);
      }
    });
  }

  async bench(chains: readonly (readonly MoveId[])[], seconds: number, seeds: number, rank = 1, size = 24): Promise<Damage[]> {
    const jobs: Job[] = [];
    for (let i = 0; i < chains.length; i += size) jobs.push({ kind: 'bench', chains: chains.slice(i, i + size), seconds, seeds, rank });
    return ((await this.run(jobs)) as Damage[][]).flat();
  }

  async play(runs: readonly BotRun[]): Promise<BotResult[]> {
    return (await this.run(runs.map((run): Job => ({ kind: 'play', run })))) as BotResult[];
  }

  async campaigns(list: readonly CampaignOptions[]): Promise<CampaignResult[]> {
    return (await this.run(list.map((options): Job => ({ kind: 'campaign', options })))) as CampaignResult[];
  }

  async close(): Promise<void> {
    await Promise.all(this.threads.map((t) => t.terminate()));
  }
}
