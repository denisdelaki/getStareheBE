/**
 * getStarehe Platform API - TypeScript Type Definitions
 * Auto-generated from OpenAPI 3.1 snapshot (9d6771fe1f4f6d545d83ad5e2f387c5f9dd62eb7) on 2026-11-25 13:21:02 UTC
 * Target: apps/member-portal, apps/admin-dashboard, apps/public-site, apps/platform-admin
 */

export interface AdminBookingCheckInRequest {
  roomId: string;
}

export interface AdminBookingListItem {
  id: string;
  reference: string;
  status: string;
  roomTitle: string;
  roomNumber: string;
  guestName: string;
  guestEmail: string;
  guestPhone: string;
  checkIn: string;
  checkOut: string;
  nights: number;
  adults: number;
  children: number;
  totalMinor: number;
  currency: string;
  createdAt: string;
  version: number;
}

export interface AdminKitchenOrder {
  id: string;
  sequentialId: string;
  fulfillment: string;
  status: string;
  tableNumber: string;
  roomNumber: string;
  customerName: string;
  specialInstructions: string;
  items: AdminKitchenOrderItem[];
  version: number;
  createdAt: string;
  updatedAt: string;
}

export interface AdminKitchenOrderItem {
  id: string;
  itemName: string;
  quantity: number;
  station: string;
  specialNotes: string;
  modifiers?: string[];
}

export interface AdminMenuItem {
  id: string;
  categoryId: string;
  categoryName: string;
  name: string;
  slug: string;
  description: string;
  priceMinor: number;
  currency: string;
  station: string;
  dietaryTags: string[];
  allergens: string[];
  imageUrl: string;
  isAvailable: boolean;
  version: number;
  updatedAt: string;
}

export interface AdminMenuItemCreateUpdateRequest {
  categoryId: string;
  name: string;
  slug: string;
  description?: string;
  priceMinor: number;
  currency?: string;
  station?: any;
  dietaryTags?: string[];
  allergens?: string[];
  imageUrl?: string;
  isAvailable?: boolean;
}

export interface AdminRoomCreateRequest {
  roomTypeId: string;
  roomNumber: string;
  floor?: string;
  status?: any;
  notes?: string;
}

export interface AdminRoomListItem {
  id: string;
  roomNumber: string;
  floor: string;
  status: string;
  notes: string;
  roomType: Record<string, any>;
  version: number;
  updatedAt: string;
}

export interface AdminRoomType {
  id: string;
  name: string;
  slug: string;
  description: string;
  baseOccupancy: number;
  maxOccupancy: number;
  basePriceMinor: number;
  currency: string;
  priceDisplay: string;
  amenities?: string[];
  images?: string[];
  isPublished: boolean;
  version: number;
  createdAt: string;
  updatedAt: string;
}

export interface AdminServiceCreateRequest {
  name: string;
  slug: string;
  category?: string;
  tag?: string;
  headline?: string;
  description?: string;
  fullDescription?: string;
  duration?: string;
  priceKes?: number;
  basePriceMinor?: number;
  currency?: string;
  priceDisplay?: string;
  imageUrl?: string;
  imageAlt?: string;
  inclusions?: string[];
  schedule?: string;
  location?: string;
  status?: any;
  isPublished?: boolean;
  sortOrder?: number;
}

export type AdminServiceCreateStatusEnum = 'draft' | 'published' | 'archived';

export interface AdminServiceListItem {
  id: string;
  name: string;
  slug: string;
  category: string;
  tag: string;
  headline: string;
  description: string;
  fullDescription: string;
  duration: string;
  priceKes: number;
  price: number;
  basePriceMinor: number;
  currency: string;
  priceDisplay: string;
  imageUrl: string;
  imageAlt: string;
  inclusions: string[];
  schedule: string;
  location: string;
  status: string;
  isPublished: boolean;
  visibility: string;
  sortOrder: number;
  version: number;
}

export interface AdminServicePublishRequest {
  publish?: boolean;
}

export interface AdminTableListItem {
  id: string;
  tableNumber: string;
  capacity: number;
  station: string;
  status: string;
  qrToken: string;
  isActive: boolean;
  version: number;
}

export interface AdminTableReservationCreateRequest {
  customerName: string;
  customerEmail: string;
  customerPhone?: string;
  reservationDate: string;
  slot: string;
  partySize?: number;
  seatingArea?: string;
  specialRequests?: string;
  tableId?: any;
}

export interface AdminTableReservationListItem {
  id: string;
  reference: string;
  status: string;
  tableNumber: string;
  customerName: string;
  customerEmail: string;
  customerPhone: string;
  reservationDate: string;
  slot: string;
  partySize: number;
  seatingArea: string;
  specialRequests: string;
  createdAt: string;
  version: number;
}

export type AdminTableStatusUpdateStatusEnum = 'available' | 'occupied' | 'reserved';

export interface AdminTimelineBar {
  bookingId: string;
  guestName: string;
  startDate: string;
  endDate: string;
  color: ColorEnum;
  status: AdminTimelineBarStatusEnum;
}

export type AdminTimelineBarStatusEnum = 'confirmed' | 'in_house';

export interface AdminTimelineRow {
  roomLabel: string;
  roomNumber: string;
  bars: AdminTimelineBar[];
}

export interface AuthSessionResponse {
  user: AuthUserResponse;
  idle_expires_at: string;
  absolute_expires_at: string;
}

export interface AuthUserResponse {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  phone: any;
  audience: string;
  tenant_id: any;
}

export type ColorEnum = 'gold' | 'dark';

export type FulfillmentEnum = 'dine_in' | 'takeaway' | 'delivery' | 'room_service';

export type KitchenOrderStatusEnum = 'received' | 'preparing' | 'ready' | 'ready_for_pickup' | 'on_the_way' | 'dispatched' | 'served' | 'collected' | 'delivered' | 'completed' | 'cancelled';

export interface LoginRequestRequest {
  identifier: string;
  password: string;
}

export interface MemberConsent {
  marketingEmail: boolean;
  marketingSms: boolean;
  thirdPartyAnalytics: boolean;
  essentialCookies: boolean;
  consentHistory: any[];
  updatedAt: string;
  version: number;
}

export interface MemberFavorite {
  id: string;
  category?: string;
  itemId?: string;
  title: string;
  subtitle?: string;
  imageUrl?: string;
  rate?: string;
  link?: string;
  metadata?: Record<string, any>;
  createdAt: string;
}

export interface MemberFavoriteCreateRequest {
  category?: string;
  itemId?: string;
  title: string;
  subtitle?: string;
  imageUrl?: string;
  rate?: string;
  link?: string;
  metadata?: Record<string, any>;
}

export interface MemberNotification {
  id: string;
  title: string;
  message: string;
  notificationType: string;
  isRead: boolean;
  readAt: any;
  actionUrl?: string;
  createdAt: string;
}

export interface MemberPreferences {
  pillow?: PillowEnum;
  dietary?: string[];
  roomLocation?: RoomLocationEnum;
  newspaper?: string;
  specialRequests?: string;
}

export interface MemberPreferencesRequest {
  pillow?: PillowEnum;
  dietary?: string[];
  roomLocation?: RoomLocationEnum;
  newspaper?: string;
  specialRequests?: string;
}

export interface MemberProfile {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  phone: any;
  preferences?: MemberPreferences;
  version: number;
}

export interface MemberReferral {
  referralCode: string;
  referralUrl: string;
  totalReferred: number;
  successfulBookings: number;
  rewardBalanceMinor: number;
  currency: string;
}

export interface MemberRegisterRequestRequest {
  first_name: string;
  last_name: string;
  email: string;
  phone?: string;
  password: string;
  marketing_consent?: boolean;
}

export type MethodEnum = 'mpesa' | 'card' | 'mpesa_stk';

export interface PatchedAdminKitchenOrderStatusUpdateRequest {
  status?: KitchenOrderStatusEnum;
}

export interface PatchedAdminRoomStatusUpdateRequest {
  status?: RoomStatusEnum;
  notes?: string;
}

export interface PatchedAdminTableStatusUpdateRequest {
  status?: AdminTableStatusUpdateStatusEnum;
}

export interface PatchedMemberConsentUpdateRequest {
  marketingEmail?: boolean;
  marketingSms?: boolean;
  thirdPartyAnalytics?: boolean;
}

export interface PatchedMemberProfileUpdateRequest {
  firstName?: string;
  lastName?: string;
  phone?: any;
  preferences?: MemberPreferencesRequest;
}

export interface PatchedPlatformTenantStatusUpdateRequestRequest {
  status?: PlatformTenantStatusUpdateRequestStatusEnum;
  reason?: string;
}

export type PillowEnum = 'soft' | 'medium' | 'firm' | 'feather' | 'hypoallergenic';

export interface PlatformPlan {
  id: string;
  name: string;
  slug: string;
  monthlyPriceMinor: number;
  currency: string;
  maxRooms: any;
  features: string[];
}

export interface PlatformTenantDetail {
  id: string;
  name: string;
  slug: string;
  businessType: string;
  status: string;
  subdomain: string;
  domains: Record<string, any>[];
  createdAt: string;
  updatedAt: string;
}

export interface PlatformTenantItem {
  id: string;
  name: string;
  subdomain: string;
  country?: string;
  propertyType: string;
  isDiningOnly: boolean;
  roomsCount: number;
  plan: string;
  priceDisplay: string;
  status: string;
  features: string[];
}

export type PlatformTenantStatusUpdateRequestStatusEnum = 'active' | 'suspended' | 'onboarding' | 'past_due' | 'cancelled';

export interface PlatformTenantStatusUpdateResponse {
  id: string;
  name: string;
  status: string;
  updatedAt: string;
  auditEventId: string;
}

export interface PublicBookingCreateRequest {
  roomSlug: string;
  checkIn: string;
  checkOut: string;
  guests?: PublicBookingGuestsInputRequest;
  guestDetails: PublicGuestDetailsRequest;
  addOns?: Record<string, any>[];
  payment?: Record<string, any>;
}

export interface PublicBookingDetail {
  reference: string;
  accessToken: string;
  status: string;
  roomTitle: string;
  roomSlug: string;
  checkIn: string;
  checkOut: string;
  datesDisplay: string;
  nights: number;
  guests: Record<string, any>;
  pricing: Record<string, any>;
  calendarInviteUrl: string;
  createdAt: string;
  version: number;
}

export interface PublicBookingGuestsInputRequest {
  adults?: number;
  children?: number;
}

export interface PublicBookingQuoteInputRequest {
  roomSlug: string;
  checkIn: string;
  checkOut: string;
  guests?: PublicBookingGuestsInputRequest;
  addOns?: Record<string, any>[];
}

export interface PublicBookingQuoteOutput {
  roomTitle: string;
  roomSlug: string;
  checkIn: string;
  checkOut: string;
  datesDisplay: string;
  nights: number;
  guests: Record<string, any>;
  pricing: PublicStayPricing;
}

export interface PublicExperience {
  id: string;
  slug: string;
  title: string;
  category: string;
  tag: string;
  headline: string;
  description: string;
  fullDescription: string;
  duration: string;
  priceKes: number;
  priceDisplay: string;
  imageUrl: string;
  imageAlt: string;
  inclusions: string[];
  schedule: string;
  location: string;
}

export interface PublicGuestDetailsRequest {
  firstName: string;
  lastName: string;
  email: string;
  phone?: string;
  specialRequests?: string;
}

export interface PublicMenuCategory {
  id: string;
  name: string;
  slug: string;
  description: string;
  items: PublicMenuItem[];
}

export interface PublicMenuItem {
  id: string;
  name: string;
  slug: string;
  description: string;
  priceMinor: number;
  currency: string;
  station: string;
  dietaryTags?: string[];
  allergens?: string[];
  imageUrl?: string;
  isAvailable: boolean;
}

export interface PublicOrderCreateRequest {
  fulfillment?: any;
  tableId?: any;
  roomNumber?: string;
  customerName?: string;
  customerPhone?: string;
  specialInstructions?: string;
  items: PublicOrderItemInputRequest[];
}

export interface PublicOrderDetail {
  id: string;
  sequentialId: string;
  trackingToken: string;
  fulfillment: string;
  status: string;
  subtotalMinor: number;
  taxMinor: number;
  totalMinor: number;
  currency: string;
  roomNumber: string;
  customerName: string;
  specialInstructions: string;
  items: PublicOrderItemDetail[];
  version: number;
  createdAt: string;
  updatedAt: string;
}

export interface PublicOrderItemDetail {
  id: string;
  itemName: string;
  quantity: number;
  unitPriceMinor: number;
  totalPriceMinor: number;
  station: string;
  specialNotes: string;
  modifiers?: string[];
}

export interface PublicOrderItemInputRequest {
  menuItemId: string;
  quantity?: number;
  specialNotes?: string;
  modifiers?: string[];
}

export interface PublicPaymentInitiateRequestRequest {
  bookingId?: any;
  orderId?: any;
  method?: any;
  phoneNumber?: string;
  returnUrl?: string;
}

export interface PublicPaymentInitiateResponse {
  paymentId: string;
  reference: string;
  status: string;
  amountMinor: number;
  currency: string;
  gateway: string;
  paymentMethod: string;
  gatewayReference: string;
  checkoutInstructions: string;
}

export interface PublicPaymentStatusResponse {
  paymentId: string;
  reference: string;
  status: string;
  amountMinor: number;
  currency: string;
  isCompleted: boolean;
  failureReason: string;
}

export interface PublicRoomDetail {
  id: string;
  name: string;
  slug: string;
  description: string;
  baseOccupancy: number;
  maxOccupancy: number;
  basePriceMinor: number;
  currency: string;
  priceDisplay: string;
  amenities?: string[];
  images?: string[];
  isPublished: boolean;
  version: number;
}

export interface PublicRoomListItem {
  id: string;
  name: string;
  slug: string;
  description: string;
  baseOccupancy: number;
  maxOccupancy: number;
  basePriceMinor: number;
  currency: string;
  priceDisplay: string;
  amenities?: string[];
  images?: string[];
  isPublished: boolean;
}

export interface PublicStayPricing {
  nightlyRateMinor: number;
  nights: number;
  roomTotalMinor: number;
  addOnsTotalMinor: number;
  taxMinor: number;
  totalAmountMinor: number;
  currency: string;
  displayTotal: string;
}

export interface PublicTableReservationCreateRequest {
  customerName: string;
  customerEmail: string;
  customerPhone?: string;
  reservationDate: string;
  slot: string;
  partySize?: number;
  seatingArea?: string;
  specialRequests?: string;
  tableId?: any;
}

export interface PublicTableReservationDetail {
  id: string;
  reference: string;
  accessToken: string;
  status: string;
  reservationDate: string;
  slot: string;
  partySize: number;
  seatingArea: string;
  tableNumber: string;
  customerName: string;
  createdAt: string;
  version: number;
}

export interface PublicTableResolve {
  id: string;
  tableNumber: string;
  capacity: number;
  station: string;
}

export interface PublicTenantBranding {
  logoUrl?: string;
  faviconUrl?: string;
  heroTitle?: string;
  heroSubtitle?: string;
  primaryColor?: string;
  accentColor?: string;
}

export interface PublicTenantConfig {
  id: string;
  name: string;
  slug: string;
  businessType: string;
  status: string;
  subdomain: string;
  capabilities: string[];
  fulfillment: Record<string, boolean>;
  branding: PublicTenantBranding;
  contact: PublicTenantContact;
}

export interface PublicTenantContact {
  email: string;
  phone?: string;
  address?: string;
}

export interface PublicTenantTheme {
  primaryColor: string;
  accentColor: string;
  backgroundColor: string;
  surfaceColor: string;
  textColor: string;
  fontFamily: string;
  headingFontFamily: string;
  cssVariables: Record<string, string>;
}

export type RoomLocationEnum = 'high_floor' | 'low_floor' | 'away_from_elevator' | 'near_elevator' | 'quiet';

export type RoomStatusEnum = 'available' | 'occupied' | 'cleaning' | 'maintenance' | 'out_of_order';

export interface SignedUploadRequestRequest {
  fileName: string;
  contentType: string;
  folder?: string;
}

export interface SignedUploadResponse {
  uploadUrl: string;
  objectKey: string;
  bucket: string;
  expiresIn: number;
}

export type StationEnum = 'kitchen' | 'bar' | 'grill' | 'pastry';
