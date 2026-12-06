import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { AuthService } from '../services/auth.service';
import { Dashboard } from './dashboard';

describe('Dashboard', () => {
  let fixture: ComponentFixture<Dashboard>;
  let http: HttpTestingController;

  const habit = { id: 1, title: 'Read', description: '', completed: false, streak: 0 };
  const anotherHabit = { ...habit, id: 2, title: 'Stretch' };

  beforeEach(async () => {
    TestBed.configureTestingModule({
      imports: [Dashboard],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    TestBed.inject(AuthService).setToken('mock-dashboard-token');
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(Dashboard);
    await fixture.whenStable();
  });

  afterEach(() => {
    localStorage.removeItem('token');
    http.verify();
  });

  it('renders an asynchronous load error without requiring another click', async () => {
    http.expectOne('/api/users/habits/').flush(null, { status: 503, statusText: 'Unavailable' });
    await fixture.whenStable();

    expect(fixture.nativeElement.textContent).toContain('Could not load habits.');
  });

  it('updates progress only after the completion response', async () => {
    http.expectOne('/api/users/habits/').flush([habit, anotherHabit]);
    const component = fixture.componentInstance;
    component.toggleCompleted(habit);
    expect(component.completionPercentage).toBe(0);

    const request = http.expectOne({ method: 'POST', url: '/api/users/habits/1/complete/' });
    expect(request.request.headers.get('Authorization')).toBe('Token mock-dashboard-token');
    expect(request.request.body).toEqual({ completed: true });
    request.flush({ ...habit, completed: true, streak: 1 });
    expect(component.completionPercentage).toBe(50);
  });

  it('removes the requested habit even if the dialog selection changes before the response', async () => {
    http.expectOne('/api/users/habits/').flush([habit, anotherHabit]);
    const component = fixture.componentInstance;
    component.openDeleteModal(habit);
    component.confirmDeleteHabit();
    const request = http.expectOne({ method: 'DELETE', url: '/api/users/habits/1/delete/' });

    component.closeDeleteModal();
    component.openDeleteModal(anotherHabit);
    request.flush({ message: 'Habit removed successfully' });

    expect(component.habits).toEqual([anotherHabit]);
    expect(component.habitToDelete).toEqual(anotherHabit);
  });
});
