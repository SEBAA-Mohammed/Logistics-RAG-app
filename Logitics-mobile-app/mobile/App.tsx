import "./global.css";
import React, { useEffect, useRef } from "react";
import {
  FlatList,
  KeyboardAvoidingView,
  Platform,
  Text,
  View,
} from "react-native";
import { StatusBar } from "expo-status-bar";
import { SafeAreaProvider, SafeAreaView } from "react-native-safe-area-context";
import { ChatInput } from "./src/components/ChatInput";
import { ErrorBanner } from "./src/components/ErrorBanner";
import { Header } from "./src/components/Header";
import { MessageBubble } from "./src/components/MessageBubble";
import { SourceSheet } from "./src/components/SourceSheet";
import { SuggestionChips } from "./src/components/SuggestionChips";
import { TypingIndicator } from "./src/components/TypingIndicator";
import type { ChatMessage } from "./src/types";
import { useChat } from "./src/useChat";

export default function App() {
  const {
    messages,
    input,
    setInput,
    loading,
    error,
    selectedSource,
    sendMessage,
    retry,
    newChat,
    openSource,
    closeSource,
  } = useChat();

  const listRef = useRef<FlatList<ChatMessage>>(null);

  useEffect(() => {
    if (messages.length > 0 || loading || error) {
      const timer = setTimeout(() => {
        listRef.current?.scrollToEnd({ animated: true });
      }, 60);
      return () => clearTimeout(timer);
    }
  }, [messages.length, loading, error]);

  return (
    <SafeAreaProvider>
      <SafeAreaView className="flex-1 bg-white" edges={["top", "bottom"]}>
        <StatusBar style="dark" />
        <KeyboardAvoidingView
          className="flex-1"
          behavior={Platform.OS === "ios" ? "padding" : "height"}
        >
          <Header onNewChat={newChat} hasMessages={messages.length > 0} />

          <FlatList
            ref={listRef}
            data={messages}
            keyExtractor={(item) => item.id}
            renderItem={({ item }) => (
              <MessageBubble message={item} onSelectSource={openSource} />
            )}
            contentContainerStyle={{
              flexGrow: 1,
              paddingHorizontal: 20,
              paddingVertical: 16,
            }}
            ItemSeparatorComponent={() => <View className="h-5" />}
            ListHeaderComponent={
              messages.length > 0 ? (
                <View className="mb-5 items-center">
                  <View className="rounded-full bg-[#f1f5f5] px-3 py-1">
                    <Text className="text-[10px] font-bold uppercase tracking-[1.2px] text-[#7e9096]">
                      Conversation
                    </Text>
                  </View>
                </View>
              ) : undefined
            }
            ListEmptyComponent={
              <SuggestionChips onSelect={(q) => sendMessage(q)} />
            }
            ListFooterComponent={
              <>
                {loading && <TypingIndicator />}
                {error && <ErrorBanner message={error} onRetry={retry} />}
              </>
            }
            onContentSizeChange={() => {
              if (messages.length > 0 || loading || error) {
                listRef.current?.scrollToEnd({ animated: true });
              }
            }}
            keyboardShouldPersistTaps="handled"
            showsVerticalScrollIndicator={false}
          />

          <ChatInput
            value={input}
            onChangeText={setInput}
            onSend={() => sendMessage()}
            loading={loading}
          />
        </KeyboardAvoidingView>

        <SourceSheet source={selectedSource} onClose={closeSource} />
      </SafeAreaView>
    </SafeAreaProvider>
  );
}
