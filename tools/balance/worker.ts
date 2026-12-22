import { parentPort } from 'node:worker_threads';
import type { MoveId } from '../../src/data/movements.ts';
import { play, type BotResult, type BotRun } from './bot.ts';
import { campaign, type CampaignOptions, type CampaignResult } from './campaign.ts';
import { measureMean, type Damage } from './dps.ts';

/** Work that a thread can do. Every job is plain data, so it survives the trip between threads. */
export type Job =
  | { readonly kind: 'bench'; readonly chains: readonly (readonly MoveId[])[]; readonly seconds: number; readonly seeds: number; readonly rank?: number }
  | { readonly kind: 'play'; readonly run: BotRun }
  | { readonly kind: 'campaign'; readonly options: CampaignOptions };
export type Done = Damage[] | BotResult | CampaignResult;

export function work(j: Job): Done {
  switch (j.kind) {
    case 'bench':
      return j.chains.map((c) => measureMean(c, j.seeds, { seconds: j.seconds, rank: j.rank }));
    case 'play':
      return play(j.run);
    case 'campaign':
      return campaign(j.options);
  }
}

parentPort?.on('message', (m: { i: number; job: Job }) => parentPort!.postMessage({ i: m.i, done: work(m.job) }));
