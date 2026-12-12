import React, { useState } from "react";
import { Pressable, Text, TextInput, View } from "react-native";
import { Icon } from "./Icon";

interface ChatInputProps {
  value: string;
  onChangeText: (text: string) => void;
  onSend: () => void;
  loading: boolean;
}

export function ChatInput({
  value,
  onChangeText,
  onSend,
  loading,
}: ChatInputProps) {
  const [focused, setFocused] = useState(false);
  const canSend = value.trim().length > 0 && !loading;

  return (
    <View className="border-t border-[#edf1f2] bg-white px-4 pb-2 pt-3">
      <View
        className={`flex-row items-center gap-2 rounded-2xl border bg-[#f9fbfb] p-1.5 pl-4 ${
          focused ? "border-[#13A89E]" : "border-[#dae5e6]"
        }`}
      >
        <TextInput
          testID="chat-input"
          value={value}
          onChangeText={onChangeText}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          onSubmitEditing={() => {
            if (canSend) {
              onSend();
            }
          }}
          placeholder="Ask a logistics question..."
          placeholderTextColor="#97a7ad"
          accessibilityLabel="Ask a logistics question"
          returnKeyType="send"
          blurOnSubmit={false}
          autoCorrect
          className="min-w-0 flex-1 py-2 text-[14px] text-[#0B2545]"
        />

        <Pressable
          testID="send-button"
          onPress={onSend}
          disabled={!canSend}
          accessibilityRole="button"
          accessibilityLabel="Send message"
          accessibilityState={{ disabled: !canSend }}
          className={`h-10 w-10 items-center justify-center rounded-full ${
            canSend ? "bg-[#13A89E] active:bg-[#087b73]" : "bg-[#cddbdc]"
          }`}
        >
          <Icon name="send" size={19} color="#ffffff" />
        </Pressable>
      </View>

      <Text className="pt-2.5 text-center text-[11px] leading-4 text-[#8a999e]">
        Informational only, not legal advice.
      </Text>
    </View>
  );
}
