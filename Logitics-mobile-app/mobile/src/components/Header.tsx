import React from "react";
import { Pressable, Text, View } from "react-native";
import { Icon } from "./Icon";

interface HeaderProps {
  onNewChat: () => void;
  hasMessages: boolean;
}

export function Header({ onNewChat, hasMessages }: HeaderProps) {
  return (
    <View className="flex-row items-center gap-3 border-b border-[#e8eef0] bg-white px-5 py-3.5">
      <View className="h-11 w-11 items-center justify-center rounded-2xl bg-[#0B2545]">
        <Icon name="truck" size={22} color="#ffffff" />
      </View>

      <View className="min-w-0 flex-1">
        <Text
          className="text-[15px] font-bold tracking-tight text-[#0B2545]"
          numberOfLines={1}
        >
          Logistics Assistant
        </Text>
        <Text className="mt-0.5 text-[12px] font-medium text-[#71818b]">
          Customs <Text className="text-[#13A89E]">•</Text> Maritime{" "}
          <Text className="text-[#13A89E]">•</Text> Road
        </Text>
      </View>

      <Pressable
        onPress={onNewChat}
        disabled={!hasMessages}
        accessibilityRole="button"
        accessibilityLabel="New chat"
        className={`flex-row items-center gap-1.5 rounded-full px-3 py-1.5 ${
          hasMessages
            ? "bg-[#eaf8f6] active:opacity-80"
            : "bg-[#f1f5f5] opacity-60"
        }`}
      >
        <Icon
          name="plus"
          size={14}
          color={hasMessages ? "#087b73" : "#71818b"}
        />
        <Text
          className={`text-[12px] font-semibold ${
            hasMessages ? "text-[#087b73]" : "text-[#71818b]"
          }`}
        >
          New chat
        </Text>
      </Pressable>
    </View>
  );
}
