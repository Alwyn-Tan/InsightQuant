import { useQuery } from "@tanstack/react-query";
import apiClient from "./client";

// Strategy types
export interface Strategy {
  id: number;
  name: string;
  description: string;
  parameters: Record<string, unknown>;
  rebalancing_frequency: string;
  created_at: string;
}

export interface StrategyListResponse {
  strategies: Strategy[];
}

const listStrategies = async (): Promise<StrategyListResponse> => {
  const response = await apiClient.get<StrategyListResponse>("/strategies");
  return response.data;
};

export const useStrategies = () => {
  return useQuery({
    queryKey: ["strategies"],
    queryFn: listStrategies,
  });
};
