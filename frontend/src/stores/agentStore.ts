import { create } from 'zustand';
import { Agent, DashboardMetrics, Conversation } from '@/types';
import { agentsApi, dashboardApi } from '@/services/api';

interface AgentStore {
  agents: Agent[];
  selectedAgent: Agent | null;
  metrics: DashboardMetrics | null;
  loading: boolean;
  error: string | null;

  fetchAgents: () => Promise<void>;
  fetchAgent: (id: string) => Promise<void>;
  createAgent: (data: Partial<Agent>) => Promise<Agent>;
  updateAgent: (id: string, data: Partial<Agent>) => Promise<void>;
  deleteAgent: (id: string) => Promise<void>;
  fetchMetrics: () => Promise<void>;
}

export const useAgentStore = create<AgentStore>((set, get) => ({
  agents: [],
  selectedAgent: null,
  metrics: null,
  loading: false,
  error: null,

  fetchAgents: async () => {
    set({ loading: true, error: null });
    try {
      const agents = await agentsApi.list();
      set({ agents, loading: false });
    } catch (error: any) {
      set({ error: error.message, loading: false });
    }
  },

  fetchAgent: async (id: string) => {
    set({ loading: true, error: null });
    try {
      const agent = await agentsApi.get(id);
      set({ selectedAgent: agent, loading: false });
    } catch (error: any) {
      set({ error: error.message, loading: false });
    }
  },

  createAgent: async (data: Partial<Agent>) => {
    set({ loading: true, error: null });
    try {
      const agent = await agentsApi.create(data);
      set(state => ({
        agents: [agent, ...state.agents],
        loading: false
      }));
      return agent;
    } catch (error: any) {
      set({ error: error.message, loading: false });
      throw error;
    }
  },

  updateAgent: async (id: string, data: Partial<Agent>) => {
    set({ loading: true, error: null });
    try {
      const updated = await agentsApi.update(id, data);
      set(state => ({
        agents: state.agents.map(a => a.id === id ? updated : a),
        selectedAgent: state.selectedAgent?.id === id ? updated : state.selectedAgent,
        loading: false
      }));
    } catch (error: any) {
      set({ error: error.message, loading: false });
      throw error;
    }
  },

  deleteAgent: async (id: string) => {
    set({ loading: true, error: null });
    try {
      await agentsApi.delete(id);
      set(state => ({
        agents: state.agents.filter(a => a.id !== id),
        selectedAgent: state.selectedAgent?.id === id ? null : state.selectedAgent,
        loading: false
      }));
    } catch (error: any) {
      set({ error: error.message, loading: false });
      throw error;
    }
  },

  fetchMetrics: async () => {
    try {
      const metrics = await dashboardApi.getMetrics();
      set({ metrics });
    } catch (error: any) {
      console.error('Error fetching metrics:', error);
    }
  },
}));
