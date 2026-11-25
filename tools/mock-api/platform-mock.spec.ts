import { mockBackend } from './index';

describe('Platform Mock Backend', () => {
  beforeEach(() => {
    mockBackend.reset();
  });

  it('should return platform overview KPIs matching Figma exactly', () => {
    const overview = mockBackend.getPlatformOverview();
    expect(overview.activeTenants).toBe(24);
    expect(overview.onboardingThisWeek).toBe(3);
    expect(overview.mrrDisplay).toBe('KES 1.26M');
    expect(overview.mrrDelta).toBe('↑ 18.6% vs October');
    expect(overview.monthlyBookings).toBe('8,420');
    expect(overview.uptimePercent).toBe(99.98);
  });

  it('should list tenants with all 4 Figma reference properties', () => {
    const tenants = mockBackend.getPlatformTenants();
    expect(tenants.length).toBe(24);

    const starehe = tenants.find((t) => t.name === 'Starehe House');
    expect(starehe).toBeTruthy();
    expect(starehe?.planPriceDisplay).toBe('Luxury · KES 65k/mo');
    expect(starehe?.usageDisplay).toBe('36 rooms · 428 bookings');
    expect(starehe?.featuresDisplay).toBe('AI · Dining · CRM');
    expect(starehe?.status).toBe('active');

    const bahari = tenants.find((t) => t.name === 'Bahari Coast');
    expect(bahari?.planPriceDisplay).toBe('Growth · KES 38k/mo');
    expect(bahari?.usageDisplay).toBe('24 rooms · 286 bookings');

    const savanna = tenants.find((t) => t.name === 'Savanna Lodge');
    expect(savanna?.planPriceDisplay).toBe('Luxury · KES 65k/mo');
    expect(savanna?.usageDisplay).toBe('18 rooms · 194 bookings');

    const acacia = tenants.find((t) => t.name === 'Acacia House');
    expect(acacia?.planPriceDisplay).toBe('Starter · KES 18k/mo');
    expect(acacia?.status).toBe('onboarding');
  });

  it('should accommodate food & drink establishments with dining-only configuration', () => {
    const tenants = mockBackend.getPlatformTenants();
    const diningTenants = tenants.filter((t) => t.isDiningOnly);
    expect(diningTenants.length).toBeGreaterThan(0);

    const swahiliGrill = tenants.find((t) => t.name === 'Swahili Coast Grill & Bar');
    expect(swahiliGrill).toBeTruthy();
    expect(swahiliGrill?.isDiningOnly).toBe(true);
    expect(swahiliGrill?.roomsCount).toBe(0);
    expect(swahiliGrill?.usageDisplay).toContain('Dining only');
    expect(swahiliGrill?.features).toContain('Dining');
  });

  it('should validate subdomain availability and reject reserved keywords', () => {
    const reservedCheck = mockBackend.checkSubdomainAvailability('admin');
    expect(reservedCheck.available).toBe(false);
    expect(reservedCheck.reason).toContain('reserved');

    const shortCheck = mockBackend.checkSubdomainAvailability('ab');
    expect(shortCheck.available).toBe(false);

    const takenCheck = mockBackend.checkSubdomainAvailability('starehe');
    expect(takenCheck.available).toBe(false);
    expect(takenCheck.reason).toContain('already taken');

    const validCheck = mockBackend.checkSubdomainAvailability('fresh-coastal-retreat');
    expect(validCheck.available).toBe(true);
  });

  it('should update tenant status with audit trail support', () => {
    const updated = mockBackend.updateTenantStatus('tenant-starehe', 'suspended', 'Overdue balance');
    expect(updated.status).toBe('suspended');

    const reactivated = mockBackend.updateTenantStatus('tenant-starehe', 'active', 'Payment confirmed');
    expect(reactivated.status).toBe('active');
  });

  it('should save onboarding drafts accommodating dining-only properties', () => {
    const draft = mockBackend.saveOnboardingDraft({
      hotelName: 'Coastal Tapas Bar',
      propertyType: 'Restaurant & Bar',
      country: 'Kenya',
      ownerEmail: 'tapas@coast.co.ke',
      subdomain: 'coastaltapas',
      numberOfRooms: 10, // Should be overridden to 0 for dining-only
      numberOfTables: 20,
      seatingCapacity: 80,
    });

    expect(draft.isDiningOnly).toBe(true);
    expect(draft.numberOfRooms).toBe(0);
    expect(draft.numberOfTables).toBe(20);
    expect(draft.seatingCapacity).toBe(80);
  });

  it('should enforce 403 CAPABILITY_DISABLED when lodging is requested for dining-only tenants', () => {
    expect(() => mockBackend.getRooms('tenant-swahili-grill' as any)).toThrow('403 CAPABILITY_DISABLED');
    expect(() => mockBackend.getBookings('tenant-swahili-grill' as any)).toThrow('403 CAPABILITY_DISABLED');
  });

  it('should manage tables, reservations, and POS receipts for dining tenants', () => {
    const tables = mockBackend.getTables('tenant-swahili-grill' as any);
    expect(tables.length).toBeGreaterThan(0);
    expect(tables[0].qrToken).toBeTruthy();

    const reservations = mockBackend.getReservations('tenant-swahili-grill' as any);
    expect(reservations.length).toBeGreaterThan(0);

    const receipt = mockBackend.createOrPrintReceipt('tenant-swahili-grill' as any, 'SG-1048', ['kitchen', 'bar']);
    expect(receipt.receiptNumber).toContain('REC-');
    expect(receipt.printerDestinations).toContain('kitchen');
    expect(receipt.printerDestinations).toContain('bar');

    // Test reprint counter
    const reprint = mockBackend.createOrPrintReceipt('tenant-swahili-grill' as any, 'SG-1048');
    expect(reprint.reprintCount).toBe(1);
  });

  it('should provide Happy Hour offers, End of Day and Server Sales reports', () => {
    const happyHours = mockBackend.getHappyHourOffers('tenant-swahili-grill' as any);
    expect(happyHours.length).toBeGreaterThan(0);
    expect(happyHours[0].discountPercent).toBe(25);

    const eod = mockBackend.getEndOfDayReport('tenant-swahili-grill' as any);
    expect(eod.totalRevenue).toBeGreaterThan(0);
    expect(eod.cashDrawer).toBeDefined();

    const serverSales = mockBackend.getServerSales('tenant-swahili-grill' as any);
    expect(serverSales.length).toBeGreaterThan(0);
    expect(serverSales[0].serverName).toBeTruthy();
  });
});
