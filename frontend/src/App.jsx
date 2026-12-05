import { Routes, Route } from "react-router-dom";
import Login from "./pages/Login.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import NewTicket from "./pages/NewTicket.jsx";
import NewExpense from "./pages/NewExpense.jsx";
import Reports from "./pages/Reports.jsx";
import NewProduction from "./pages/NewProduction.jsx";
import Stock from "./pages/Stock.jsx";
import Outstanding from "./pages/Outstanding.jsx";
import Corrections from "./pages/Corrections.jsx";
import Murugan from "./pages/Murugan.jsx";
import Users from "./pages/Users.jsx";
import Labour from "./pages/Labour.jsx";
import Staff from "./pages/Staff.jsx";
import Attendance from "./pages/Attendance.jsx";
import Payroll from "./pages/Payroll.jsx";
import MyRecord from "./pages/MyRecord.jsx";
import Diesel from "./pages/Diesel.jsx";
import FuelReadings from "./pages/FuelReadings.jsx";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Login />} />
      <Route path="/dashboard" element={<Dashboard />} />
      <Route path="/production/new" element={<NewProduction />} />
      <Route path="/stock" element={<Stock />} />
      <Route path="/outstanding" element={<Outstanding />} />
      <Route path="/corrections" element={<Corrections />} />
      <Route path="/murugan" element={<Murugan />} />
      <Route path="/users" element={<Users />} />
      <Route path="/labour" element={<Labour />} />
      <Route path="/staff" element={<Staff />} />
      <Route path="/attendance" element={<Attendance />} />
      <Route path="/payroll" element={<Payroll />} />
      <Route path="/my-record" element={<MyRecord />} />
      <Route path="/diesel" element={<Diesel />} />
      <Route path="/fuel" element={<FuelReadings />} />
      <Route path="/reports" element={<Reports />} />
      <Route path="/tickets/new" element={<NewTicket />} />
      <Route path="/expenses/new" element={<NewExpense />} />
    </Routes>
  );
}
