import { Routes } from '@angular/router';
import {Login} from './pages/login/login';
import {Dashboard} from './pages/dashboard/dashboard';


export const routes: Routes = [
  { path: '', component: Login }, // Default route → Login
  { path: 'dashboard', component: Dashboard }, // Dashboard route
  { path: '**', redirectTo: '' }, // Any unknown route → redirect to Login
];
