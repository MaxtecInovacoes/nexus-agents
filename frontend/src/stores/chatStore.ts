import { create } from 'zustand';
import { Message, Conversation } from '@/types';
import { chatApi } from '@/services/api';

interface ChatStore {
  conversations: Conversation[];
  activeConversation: Conversation | null;
  messages: Message[];
  loading: boolean;
  sending: boolean;

  fetchConversations: (agentId: string) => Promise<void>;
  setActiveConversation: (conv: Conversation | null) => void;
  fetchMessages: (conversationId: string) => Promise<void>;
  sendMessage: (agentId: string, message: string, userId?: string) => Promise<string>;
}

export const useChatStore = create<ChatStore>((set, get) => ({
  conversations: [],
  activeConversation: null,
  messages: [],
  loading: false,
  sending: false,

  fetchConversations: async (agentId: string) => {
    set({ loading: true });
    try {
      const conversations = await chatApi.getConversations(agentId);
      set({ conversations, loading: false });
    } catch (error) {
      set({ loading: false });
    }
  },

  setActiveConversation: (conv: Conversation | null) => {
    set({ activeConversation: conv });
  },

  fetchMessages: async (conversationId: string) => {
    set({ loading: true });
    try {
      const messages = await chatApi.getMessages(conversationId);
      set({ messages, loading: false });
    } catch (error) {
      set({ loading: false });
    }
  },

  sendMessage: async (agentId: string, message: string, userId?: string) => {
    set({ sending: true });
    try {
      const response = await chatApi.send(agentId, { message, user_id: userId });
      set(state => ({
        messages: [
          ...state.messages,
          {
            id: response.message_id,
            conversation_id: response.conversation_id,
            role: 'user' as const,
            content: message,
            metadata: {},
            created_at: new Date().toISOString(),
          },
          {
            id: `${response.message_id}_resp`,
            conversation_id: response.conversation_id,
            role: 'assistant' as const,
            content: response.message,
            metadata: {},
            created_at: new Date().toISOString(),
          },
        ],
        sending: false,
      }));
      return response.message;
    } catch (error) {
      set({ sending: false });
      throw error;
    }
  },
}));
