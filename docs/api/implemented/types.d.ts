/**
 * getStarehe Platform API - TypeScript Type Definitions
 * Auto-generated from OpenAPI 3.1 snapshot (28cf03b227c11e2c48fe62752780a65ed6ea68b1) on 2026-12-21 09:32:27 UTC
 * Target: apps/member-portal, apps/admin-dashboard, apps/public-site, apps/platform-admin
 */

export interface AdminBookingCheckInRequest {
  roomId: string;
}

export interface AdminBookingListItem {
  id: string;
  reference: string;
  status: string;
  roomTypeId: string;
  memberLinked: boolean;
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

export interface AdminGuestListItem {
  id: string;
  name: string;
  email: string;
  phone: string;
  staysCount: number;
  stays: string;
  lifetimeValue: number;
  currency: string;
  segment: string;
  nextVisit: string;
  nextVisitDetails: string;
  preferences: string;
  notes: string;
  createdAt: any;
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
  categoryId?: string;
  category?: string;
  name: string;
  slug?: any;
  description?: string;
  priceMinor: number;
  currency?: string;
  station?: any;
  dietaryTags?: string[];
  allergens?: string[];
  imageUrl?: string;
  isAvailable?: boolean;
}

export interface AdminPaymentRefundRequestRequest {
  reason: string;
}

export interface AdminPaymentRefundResponse {
  payment: AdminPaymentTransaction;
  summary: AdminPaymentsSummary;
}

export interface AdminPaymentTransaction {
  id: string;
  reference: string;
  tenantId: string;
  guestName: string;
  description: string;
  gateway: string;
  paymentMethod: string;
  method: string;
  methodDisplay: string;
  amountMinor: number;
  amount: number;
  currency: string;
  status: string;
  displayStatus: string;
  bookingId: any;
  orderId: any;
  gatewayReference: string;
  phoneNumber: string;
  failureReason: string;
  refundReason: string;
  createdAt: string;
  updatedAt: string;
  version: number;
}

export interface AdminPaymentsListResponse {
  items: AdminPaymentTransaction[];
  summary: AdminPaymentsSummary;
}

export interface AdminPaymentsSummary {
  currency: string;
  collectedMinor: number;
  succeededCount: number;
  pendingMinor: number;
  pendingCount: number;
  refundedMinor: number;
  refundedCount: number;
  failedCount: number;
  totalCount: number;
  successRate: number;
}

export interface AdminRoomCreateRequest {
  roomTypeId: string;
  roomNumber: string;
  floor?: string;
  status?: any;
  notes?: string;
  images?: string[];
}

export interface AdminRoomListItem {
  id: string;
  roomNumber: string;
  floor: string;
  status: string;
  statusDisplay: string;
  notes: string;
  images: string[];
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
  images: string[];
  isPublished: boolean;
  status: string;
  statusDisplay: string;
  availableUnits: number;
  occupiedUnits: number;
  totalUnits: number;
  version: number;
  createdAt: string;
  updatedAt: string;
}

export interface AdminRoomTypeCreateRequest {
  name: string;
  description: string;
  basePriceMinor: number;
  baseOccupancy?: number;
  maxOccupancy?: number;
  amenities?: string[];
  images?: string[];
  isPublished?: boolean;
}

export interface AdminRoomTypePage {
  items: AdminRoomType[];
  nextCursor: any;
  hasMore: boolean;
  canCreate: boolean;
}

export interface AdminRoomTypeUpdateRequest {
  name?: string;
  description?: string;
  basePriceMinor?: number;
  baseOccupancy?: number;
  maxOccupancy?: number;
  amenities?: string[];
  images?: string[];
  isPublished?: boolean;
}

export interface AdminRoomUpdateRequest {
  roomTypeId?: string;
  roomNumber?: string;
  floor?: string;
  status?: RoomStatusEnum;
  notes?: string;
  images?: string[];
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
  images?: string[];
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

export interface AdminStaffCreateRequestRequest {
  email: string;
  firstName?: string;
  first_name?: string;
  lastName?: string;
  last_name?: string;
  name?: string;
  phone?: string;
  role?: string;
}

export interface AdminStaffListItem {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  name: string;
  phone?: any;
  role: string;
  isActive: boolean;
  mustChangePassword: boolean;
  tempPasswordExpiresAt: any;
  createdAt: string;
}

export interface AdminStaffResetPasswordRequestRequest {
  reason?: string;
}

export interface AdminStayChange {
  id: string;
  reference: string;
  status: string;
  roomTypeId: string;
  memberLinked: boolean;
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
  roomId: string;
  roomStatus: string;
  roomVersion: number;
}

export interface AdminStayCode {
  id: string;
  reference: string;
  status: string;
  roomTypeId: string;
  memberLinked: boolean;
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
  roomId: string;
  roomStatus: string;
  roomVersion: number;
  linkCode: string;
  linkCodeExpiresAt: string;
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
  role?: string;
  tenant_id: any;
  must_change_password?: boolean;
  mustChangePassword?: boolean;
}

export type CapabilitiesEnum = 'lodging' | 'dining' | 'experiences' | 'loyalty' | 'crm' | 'aiConcierge' | 'favorites' | 'tableReservations' | 'qrTableOrdering' | 'posQuickBilling' | 'happyHourOffers' | 'splitBill' | 'printerRouting';

export interface ChangePasswordRequestRequest {
  currentPassword?: string;
  current_password?: string;
  newPassword?: string;
  new_password?: string;
}

export type ColorEnum = 'gold' | 'dark';

export interface ExperienceReviewPage {
  nextCursor: any;
  hasMore: boolean;
  items: Review[];
  count: number;
  average: any;
}

export type FulfillmentEnum = 'dine_in' | 'takeaway' | 'delivery' | 'room_service';

export type KitchenOrderStatusEnum = 'received' | 'preparing' | 'ready' | 'ready_for_pickup' | 'on_the_way' | 'dispatched' | 'served' | 'collected' | 'delivered' | 'completed' | 'cancelled';

export interface LinkStayRequest {
  code: string;
}

export interface LoginRequestRequest {
  identifier: string;
  password: string;
}

export interface MemberBooking {
  id: string;
  experienceId: string;
  title: string;
  startsAt: string;
  status: string;
  rating: any;
  comment: string;
  canReview: boolean;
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

export interface MemberStay {
  id: string;
  reference: string;
  roomNumber: string;
  roomTitle: string;
  roomSlug: string;
  checkIn: string;
  checkOut: string;
  nights: number;
  adults: number;
  children: number;
  totalMinor: number;
  status: string;
  version: number;
}

export interface MemberStayPage {
  items: MemberStay[];
  nextCursor: any;
  hasMore: boolean;
}

export interface MemberVisitPage {
  nextCursor: any;
  hasMore: boolean;
  items: MemberBooking[];
}

export type MethodEnum = 'mpesa' | 'card' | 'mpesa_stk';

export interface PatchedAdminKitchenOrderStatusUpdateRequest {
  status?: KitchenOrderStatusEnum;
}

export interface PatchedAdminRoomStatusUpdateRequest {
  status?: RoomStatusEnum;
  notes?: string;
}

export interface PatchedAdminRoomTypeUpdateRequest {
  name?: string;
  description?: string;
  basePriceMinor?: number;
  baseOccupancy?: number;
  maxOccupancy?: number;
  amenities?: string[];
  images?: string[];
  isPublished?: boolean;
}

export interface PatchedAdminRoomUpdateRequest {
  roomTypeId?: string;
  roomNumber?: string;
  floor?: string;
  status?: RoomStatusEnum;
  notes?: string;
  images?: string[];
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

export interface PatchedPlatformTenantCapabilitiesRequest {
  capabilities?: CapabilitiesEnum[];
  expectedCapabilities?: string[];
  reason?: string;
}

export interface PatchedPlatformTenantStatusUpdateRequestRequest {
  status?: PlatformTenantStatusUpdateRequestStatusEnum;
  reason?: string;
}

export interface PatchedVisitStatusRequest {
  status?: VisitStatusStatusEnum;
}

export type PillowEnum = 'soft' | 'medium' | 'firm' | 'feather' | 'hypoallergenic';

export interface PlatformAdminPasswordResetRequestRequest {
  reason?: string;
}

export interface PlatformPlan {
  id: string;
  name: string;
  slug: string;
  monthlyPriceMinor: number;
  currency: string;
  maxRooms: any;
  features: string[];
}

export interface PlatformTenantCapabilitiesResponse {
  capabilities: string[];
}

export interface PlatformTenantCreateRequestRequest {
  name?: string;
  hotelName?: string;
  slug?: string;
  subdomain?: string;
  businessType?: string;
  business_type?: string;
  propertyType?: string;
  isDiningOnly?: boolean;
  is_dining_only?: boolean;
  country?: string;
  roomsCount?: number;
  numberOfRooms?: number;
  plan?: string;
  planSlug?: string;
  features?: string[];
  capabilities?: string[];
  fulfillment?: Record<string, boolean>;
  ownerEmail?: any;
  owner_email?: any;
  status?: any;
  branding?: Record<string, any>;
  contact?: Record<string, any>;
}

export type PlatformTenantCreateRequestStatusEnum = 'active' | 'onboarding' | 'draft' | 'provisioning';

export interface PlatformTenantDetail {
  id: string;
  tenantId: string;
  name: string;
  slug: string;
  businessType: string;
  status: string;
  subdomain: string;
  url: string;
  publicUrl: string;
  memberUrl: string;
  adminUrl: string;
  links: Record<string, string>;
  domains: Record<string, any>[];
  createdAt: string;
  updatedAt: string;
}

export interface PlatformTenantItem {
  id: string;
  tenantId: string;
  name: string;
  slug: string;
  subdomain: string;
  url: string;
  publicUrl: string;
  memberUrl: string;
  adminUrl: string;
  links: Record<string, string>;
  country: string;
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
  images: string[];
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
  images: string[];
  isPublished: boolean;
  status: string;
  statusDisplay: string;
  availableUnits: number;
  occupiedUnits: number;
  totalUnits: number;
  rooms: Record<string, any>[];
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
  images: string[];
  isPublished: boolean;
  status: string;
  statusDisplay: string;
  availableUnits: number;
  occupiedUnits: number;
  totalUnits: number;
  rooms: Record<string, any>[];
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
  urls?: Record<string, string>;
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

export interface RequestVisitRequest {
  experienceId: string;
  startsAt: string;
}

export interface Review {
  rating: number;
  comment: string;
  reviewedAt: string;
}

export interface ReviewRequest {
  rating: number;
  comment: string;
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

export interface StaffBooking {
  id: string;
  experienceId: string;
  title: string;
  startsAt: string;
  status: string;
  memberName: string;
}

export interface StaffVisitPage {
  nextCursor: any;
  hasMore: boolean;
  items: StaffBooking[];
}

export type StationEnum = 'kitchen' | 'bar' | 'grill' | 'pastry';

export interface TemporaryCredentials {
  userId: string;
  email: string;
  temporaryPassword: string;
  expiresAt: string;
  mustChangePassword?: boolean;
}

export type VisitStatusStatusEnum = 'confirmed' | 'completed' | 'cancelled';
