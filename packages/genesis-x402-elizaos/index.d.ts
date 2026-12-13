export interface GenesisActionSpec {
  name: string;
  description: string;
  endpoint: string;
  priceUsdc: number;
}

export declare const genesisX402Plugin: {
  name: string;
  description: string;
  actions: GenesisActionSpec[];
};

export declare function createGenesisX402Caller(options?: {
  gatewayUrl?: string;
  paidFetch?: typeof fetch;
}): (endpoint: string, body?: Record<string, unknown>) => Promise<unknown>;
