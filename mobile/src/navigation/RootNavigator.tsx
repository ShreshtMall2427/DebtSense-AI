import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { Ionicons } from '@expo/vector-icons';
import { useAuthStore } from '../store/useAuthStore';
import { useThemeColors } from '../components/UI';

import { SplashScreen } from '../screens/SplashScreen';
import { LoginScreen } from '../screens/LoginScreen';
import { DashboardScreen } from '../screens/DashboardScreen';
import { ProjectsScreen } from '../screens/ProjectsScreen';
import { ApprovalCenterScreen } from '../screens/ApprovalCenterScreen';
import { AnalyticsScreen } from '../screens/AnalyticsScreen';
import { UploadsCenterScreen } from '../screens/UploadsCenterScreen';
import { TasksScreen } from '../screens/TasksScreen';
import { ProfileSettingsScreen } from '../screens/ProfileSettingsScreen';
import { RepositoryIntegrationScreen } from '../screens/RepositoryIntegrationScreen';
import { TechnicalDebtAnalysisScreen } from '../screens/TechnicalDebtAnalysisScreen';
import { AiAgentsScreen } from '../screens/AiAgentsScreen';
import { NotificationsScreen } from '../screens/NotificationsScreen';

const Stack = createNativeStackNavigator();
const Tab = createBottomTabNavigator();

function ManagerTabs() {
  const colors = useThemeColors();
  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        headerStyle: { backgroundColor: colors.primary },
        headerTintColor: '#FFFFFF',
        tabBarStyle: { backgroundColor: colors.surface, borderTopColor: colors.border },
        tabBarActiveTintColor: colors.secondary,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarIcon: ({ color, size }) => {
          const iconMap: Record<string, keyof typeof Ionicons.glyphMap> = {
            Dashboard: 'grid-outline',
            Projects: 'folder-outline',
            Approvals: 'checkmark-circle-outline',
            Analytics: 'bar-chart-outline',
            Profile: 'person-outline',
          };
          return <Ionicons name={iconMap[route.name] || 'ellipse-outline'} size={size} color={color} />;
        },
      })}
    >
      <Tab.Screen name="Dashboard" component={DashboardScreen} />
      <Tab.Screen name="Projects" component={ProjectsScreen} />
      <Tab.Screen name="Approvals" component={ApprovalCenterScreen} />
      <Tab.Screen name="Analytics" component={AnalyticsScreen} />
      <Tab.Screen name="Profile" component={ProfileSettingsScreen} />
    </Tab.Navigator>
  );
}

function DeveloperTabs() {
  const colors = useThemeColors();
  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        headerStyle: { backgroundColor: colors.primary },
        headerTintColor: '#FFFFFF',
        tabBarStyle: { backgroundColor: colors.surface, borderTopColor: colors.border },
        tabBarActiveTintColor: colors.secondary,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarIcon: ({ color, size }) => {
          const iconMap: Record<string, keyof typeof Ionicons.glyphMap> = {
            Dashboard: 'grid-outline',
            Projects: 'folder-outline',
            Uploads: 'cloud-upload-outline',
            Tasks: 'list-outline',
            Profile: 'person-outline',
          };
          return <Ionicons name={iconMap[route.name] || 'ellipse-outline'} size={size} color={color} />;
        },
      })}
    >
      <Tab.Screen name="Dashboard" component={DashboardScreen} />
      <Tab.Screen name="Projects" component={ProjectsScreen} />
      <Tab.Screen name="Uploads" component={UploadsCenterScreen} />
      <Tab.Screen name="Tasks" component={TasksScreen} />
      <Tab.Screen name="Profile" component={ProfileSettingsScreen} />
    </Tab.Navigator>
  );
}

export function RootNavigator() {
  const user = useAuthStore((s) => s.user);
  const isHydrated = useAuthStore((s) => s.isHydrated);
  const colors = useThemeColors();

  if (!isHydrated) {
    return <SplashScreen />;
  }

  return (
    <NavigationContainer>
      <Stack.Navigator
        screenOptions={{
          headerStyle: { backgroundColor: colors.primary },
          headerTintColor: '#FFFFFF',
        }}
      >
        {!user ? (
          <Stack.Screen name="Login" component={LoginScreen} options={{ headerShown: false }} />
        ) : (
          <>
            <Stack.Screen
              name="MainTabs"
              component={user.role_name === 'manager' ? ManagerTabs : DeveloperTabs}
              options={{ headerShown: false }}
            />
            <Stack.Screen
              name="RepositoryIntegration"
              component={RepositoryIntegrationScreen}
              options={{ title: 'Repository Integration' }}
            />
            <Stack.Screen
              name="TechnicalDebtAnalysis"
              component={TechnicalDebtAnalysisScreen}
              options={{ title: 'Technical Debt Analysis' }}
            />
            <Stack.Screen
              name="AiAgents"
              component={AiAgentsScreen}
              options={{ title: 'AI Agents & Proposals' }}
            />
            <Stack.Screen
              name="Notifications"
              component={NotificationsScreen}
              options={{ title: 'Notifications' }}
            />
          </>
        )}
      </Stack.Navigator>
    </NavigationContainer>
  );
}
